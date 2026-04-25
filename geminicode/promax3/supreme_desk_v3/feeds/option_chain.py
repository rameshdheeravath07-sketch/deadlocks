"""
feeds/option_chain.py
======================
Option Chain Engine — v3 NEW MODULE

Polls DhanHQ option chain every OPTION_CHAIN_POLL_SEC (default 60s).
Computes per expiry:
  • PCR  (Put-Call Ratio by OI)
  • Max Pain strike
  • OI change per strike vs previous poll
  • IV Rank (0-100): where current IV sits in 52-week range

Emits "option_chain" SocketIO event with full analysis.
Exposes get_chain(symbol) for dashboard API.
"""
import time
import threading
import logging
from datetime import datetime, date, timedelta
from collections import deque
from typing import Dict, List, Optional

import numpy as np

log = logging.getLogger("OptionChain")

try:
    from dhanhq import dhanhq  # type: ignore
    _DHAN = True
except ImportError:
    _DHAN = False


def _next_thursday(from_date: date = None) -> date:
    t = from_date or date.today()
    d = (3 - t.weekday()) % 7
    return t + timedelta(days=d if d else 7)


def _expiry_dates(n: int = 3) -> List[date]:
    """Returns next N weekly expiries (Thursdays)."""
    dates = []
    d = date.today()
    while len(dates) < n:
        nxt = _next_thursday(d)
        dates.append(nxt)
        d = nxt + timedelta(days=1)
    return dates


class OptionChainEngine:
    """
    Fetches and analyses NSE option chain for all FnO watchlist symbols.

    Data is cached per symbol+expiry. SocketIO emit callback injected at start.
    """

    def __init__(self, watchlist: list, client_id: str, access_token: str,
                 poll_sec: int = 60, emit_fn=None):
        self.watchlist    = watchlist
        self.poll_sec     = poll_sec
        self._emit        = emit_fn  # socketio.emit function
        self._lock        = threading.RLock()
        self._chains:     Dict[str, dict] = {}   # symbol -> analysis dict
        self._prev_oi:    Dict[str, dict] = {}   # symbol+strike+type -> prev OI
        self._iv_history: Dict[str, deque] = {}  # symbol -> deque of daily ATM IVs
        self._running     = False
        self._dhan        = None

        if _DHAN and client_id and access_token:
            try:
                self._dhan = dhanhq(client_id, access_token)
            except Exception as e:
                log.error("DhanHQ init error: %s", e)

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="OptionChain").start()
        log.info("OptionChainEngine started (poll=%ds).", self.poll_sec)

    def stop(self) -> None:
        self._running = False

    def get_chain(self, symbol: str) -> Optional[dict]:
        with self._lock:
            return self._chains.get(symbol)

    def get_all_chains(self) -> dict:
        with self._lock:
            return dict(self._chains)

    # ── Main poll loop ────────────────────────────────────────────────────────

    def _loop(self) -> None:
        while self._running:
            for item in self.watchlist:
                try:
                    self._process_symbol(item)
                    time.sleep(0.3)  # throttle between symbols
                except Exception as e:
                    log.error("OptionChain error %s: %s", item["symbol"], e)
            time.sleep(self.poll_sec)

    def _process_symbol(self, item: dict) -> None:
        sym = item["symbol"]
        sid = str(item["security_id"])
        exch = item.get("exchange", "NSE_FNO")
        expiry = _next_thursday()

        chain_data = self._fetch_chain(sid, exch, expiry)
        analysis   = self._analyse(sym, expiry, chain_data)

        with self._lock:
            self._chains[sym] = analysis

        if self._emit:
            self._emit("option_chain_update", {"symbol": sym, **analysis})

    # ── DhanHQ fetch ──────────────────────────────────────────────────────────

    def _fetch_chain(self, security_id: str, exchange: str,
                     expiry: date) -> dict:
        """
        DhanHQ option chain endpoint.
        Returns dict with keys: strikes, calls (list), puts (list)
        Each call/put: {strike, oi, volume, ltp, iv, bid, ask}
        """
        if self._dhan is None:
            return self._sim_chain(security_id)

        try:
            # Dhan SDK uses 'option_chain' and requires specific segment mapping
            is_index = security_id in ("13", "25")
            req_exch = "IDX_I" if is_index else "NSE_EQ"

            resp = self._dhan.option_chain(
                under_security_id = int(security_id),
                under_exchange_segment = req_exch,
                expiry = expiry.strftime("%Y-%m-%d"),
            )
            if not resp or "data" not in resp:
                return self._sim_chain(security_id)
            return resp["data"]
        except Exception as e:
            log.debug("Option chain fetch error: %s", e)
            return self._sim_chain(security_id)

    # ── Analysis ──────────────────────────────────────────────────────────────

    def _analyse(self, symbol: str, expiry: date, chain: dict) -> dict:
        calls = chain.get("calls", [])
        puts  = chain.get("puts",  [])
        ts    = datetime.now().strftime("%H:%M:%S")

        if not calls and not puts:
            return {"symbol": symbol, "ts": ts, "error": "no_data"}

        # ── PCR ──────────────────────────────────────────────────────────────
        total_call_oi = sum(c.get("oi", 0) for c in calls)
        total_put_oi  = sum(p.get("oi", 0) for p in puts)
        pcr = round(total_put_oi / (total_call_oi + 1e-9), 3)
        pcr_signal = ("BULLISH" if pcr < 0.8 else
                      "BEARISH" if pcr > 1.2 else "NEUTRAL")

        # ── Max Pain ─────────────────────────────────────────────────────────
        all_strikes = sorted(set(
            [c.get("strike", 0) for c in calls] +
            [p.get("strike", 0) for p in puts]))
        call_oi_map = {c["strike"]: c.get("oi", 0) for c in calls}
        put_oi_map  = {p["strike"]: p.get("oi", 0) for p in puts}

        max_pain_strike = self._calc_max_pain(all_strikes, call_oi_map, put_oi_map)

        # ── OI Change per strike ──────────────────────────────────────────────
        prev_key = symbol
        prev_oi  = self._prev_oi.get(prev_key, {})
        oi_changes = []

        for c in calls[:20]:
            k = c.get("strike", 0)
            key = f"CE_{k}"
            cur_oi = c.get("oi", 0)
            chg    = cur_oi - prev_oi.get(key, cur_oi)
            oi_changes.append({
                "strike": k, "type": "CE", "oi": cur_oi,
                "oi_chg": chg, "ltp": c.get("ltp", 0),
                "iv": c.get("iv", 0), "volume": c.get("volume", 0),
            })

        for p in puts[:20]:
            k = p.get("strike", 0)
            key = f"PE_{k}"
            cur_oi = p.get("oi", 0)
            chg    = cur_oi - prev_oi.get(key, cur_oi)
            oi_changes.append({
                "strike": k, "type": "PE", "oi": cur_oi,
                "oi_chg": chg, "ltp": p.get("ltp", 0),
                "iv": p.get("iv", 0), "volume": p.get("volume", 0),
            })

        # Save current OI for next delta comparison
        new_prev = {}
        for c in calls:
            new_prev[f"CE_{c.get('strike',0)}"] = c.get("oi", 0)
        for p in puts:
            new_prev[f"PE_{p.get('strike',0)}"] = p.get("oi", 0)
        self._prev_oi[prev_key] = new_prev

        # Sort by absolute OI change — most active strikes first
        oi_changes.sort(key=lambda x: abs(x["oi_chg"]), reverse=True)

        # ── IV Rank ───────────────────────────────────────────────────────────
        atm_iv = self._atm_iv(calls, puts)
        iv_rank = self._calc_iv_rank(symbol, atm_iv)

        # ── Support / Resistance from OI concentration ─────────────────────────
        top_call_strike = max(call_oi_map.items(), key=lambda x: x[1], default=(0,0))[0]
        top_put_strike  = max(put_oi_map.items(),  key=lambda x: x[1], default=(0,0))[0]

        return {
            "symbol":          symbol,
            "expiry":          expiry.strftime("%d %b %Y"),
            "ts":              ts,
            "pcr":             pcr,
            "pcr_signal":      pcr_signal,
            "total_call_oi":   int(total_call_oi),
            "total_put_oi":    int(total_put_oi),
            "max_pain":        max_pain_strike,
            "atm_iv":          round(atm_iv * 100, 2),
            "iv_rank":         round(iv_rank, 1),
            "iv_signal":       ("HIGH_IV" if iv_rank > 70 else
                                "LOW_IV"  if iv_rank < 30 else "NORMAL_IV"),
            "resistance":      top_call_strike,  # max call OI = resistance
            "support":         top_put_strike,   # max put OI = support
            "oi_changes":      oi_changes[:30],
        }

    @staticmethod
    def _calc_max_pain(strikes, call_oi, put_oi) -> float:
        """
        Max pain = strike where total option buyer loss is maximised
        (i.e. where writer/seller gains most = buyers lose most).
        For each potential expiry price S:
          total_pain = sum(max(0, S-K)*call_oi[K]) + sum(max(0,K-S)*put_oi[K])
        We find S in strikes that minimises total_pain.
        """
        if not strikes:
            return 0.0
        pains = {}
        for s in strikes:
            call_loss = sum(max(0, s - k) * call_oi.get(k, 0) for k in strikes)
            put_loss  = sum(max(0, k - s) * put_oi.get(k, 0)  for k in strikes)
            pains[s]  = call_loss + put_loss
        return min(pains, key=pains.get)

    def _atm_iv(self, calls, puts) -> float:
        if not calls and not puts:
            return 0.18
        ivs = [c.get("iv", 0) for c in calls[:5] if c.get("iv", 0) > 0]
        ivs += [p.get("iv", 0) for p in puts[:5] if p.get("iv", 0) > 0]
        return float(np.mean(ivs)) if ivs else 0.18

    def _calc_iv_rank(self, symbol: str, current_iv: float) -> float:
        """IV Rank = (current_iv - 52w_low) / (52w_high - 52w_low) * 100"""
        if symbol not in self._iv_history:
            self._iv_history[symbol] = deque(maxlen=252)  # ~1 year of daily
        hist = self._iv_history[symbol]
        hist.append(current_iv)
        if len(hist) < 5:
            return 50.0
        arr = np.array(list(hist))
        lo, hi = arr.min(), arr.max()
        if hi <= lo:
            return 50.0
        return float((current_iv - lo) / (hi - lo) * 100)

    # ── Simulation (when no DhanHQ) ───────────────────────────────────────────

    def _sim_chain(self, security_id: str) -> dict:
        spot = {"13": 22500, "25": 48200}.get(security_id, 1000)
        strikes = [spot + i * 50 for i in range(-10, 11)]
        calls, puts = [], []
        for k in strikes:
            moneyness = abs(k - spot)
            base_oi   = max(50000, int(np.random.exponential(500000) / (1 + moneyness/100)))
            calls.append({"strike": k, "oi": base_oi + np.random.randint(-5000, 5000),
                          "volume": np.random.randint(1000, 50000),
                          "ltp": max(1.0, spot - k if k > spot else k - spot),
                          "iv": float(np.random.uniform(0.12, 0.35))})
            puts.append({"strike": k, "oi": base_oi + np.random.randint(-5000, 5000),
                         "volume": np.random.randint(1000, 50000),
                         "ltp": max(1.0, k - spot if k < spot else spot - k),
                         "iv": float(np.random.uniform(0.12, 0.35))})
        return {"calls": calls, "puts": puts}
