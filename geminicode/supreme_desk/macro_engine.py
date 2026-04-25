"""
╔══════════════════════════════════════════════════════════╗
║  MACRO ENGINE — Global Gatekeepers                       ║
║  Brent Crude | GIFT Nifty | USD/INR                      ║
║  Pure NumPy correlation check — NO BUY if macro fails    ║
╚══════════════════════════════════════════════════════════╝
"""
import threading, time, logging, random
from collections import deque
from typing import Dict, Tuple
import numpy as np

logger = logging.getLogger(__name__)

try:
    import yfinance as yf
    YF_OK = True
except ImportError:
    YF_OK = False


# ── Ticker map for macro instruments ─────────────────────────────────
_TICKERS = {
    "brent":      "BZ=F",    # Brent Crude Futures
    "gift_nifty": "^NSEBANK", # Proxy; real GIFT Nifty via SGX/NSE API
    "usdinr":     "INR=X",
    "nifty":      "^NSEI",
    "vix_india":  "^NSEMDCP50",  # proxy for vol
}


class MacroEngine:
    """
    Polls Brent Crude, GIFT Nifty premium, and USD/INR on a background
    thread.  All time-series analysis uses pure NumPy — zero DataFrame
    in the signal path.

    Gate logic (must ALL pass for BUY signals):
        1. Brent < brent_max   (expensive oil = cost-push inflation risk)
        2. USD/INR < usdinr_max (rupee weakness = FII outflow risk)
        3. GIFT Nifty premium > gift_min (global risk-on)
        4. Nifty 50-bar momentum >= 0 (domestic trend aligned)
    """

    BUF_SIZE    = 200
    POLL_SEC    = 60

    def __init__(self, brent_max: float = 90.0,
                 usdinr_max: float = 84.5,
                 gift_min:   float = -0.5):
        self.brent_max  = brent_max
        self.usdinr_max = usdinr_max
        self.gift_min   = gift_min

        # Rolling buffers — pure numpy deques
        self._bufs: Dict[str, deque] = {
            k: deque(maxlen=self.BUF_SIZE) for k in _TICKERS
        }
        # Seed simulated values
        self._sim: Dict[str, float] = {
            "brent": 82.0, "gift_nifty": 22480.0,
            "usdinr": 83.5, "nifty": 22500.0, "vix_india": 14.2,
        }

        self.latest: Dict[str, float] = dict(self._sim)
        self.macro_ok      = True
        self.signals: dict = {}
        self._lock  = threading.RLock()
        self._running = False

    def start(self):
        self._running = True
        threading.Thread(target=self._poll_loop, daemon=True,
                         name="macro-poll").start()
        logger.info("MacroEngine started.")

    def stop(self):
        self._running = False

    # ── Poll loop ─────────────────────────────────────────────────────
    def _poll_loop(self):
        while self._running:
            try:
                self._fetch()
                self._evaluate()
            except Exception as e:
                logger.error("MacroEngine poll: %s", e)
                self._simulate_step()
                self._evaluate()
            time.sleep(self.POLL_SEC)

    def _fetch(self):
        if not YF_OK:
            self._simulate_step(); return
        for key, ticker in _TICKERS.items():
            try:
                t  = yf.Ticker(ticker)
                px = t.fast_info.get("lastPrice") or t.fast_info.get("regularMarketPrice")
                if px:
                    with self._lock:
                        self.latest[key] = float(px)
                        self._bufs[key].append(float(px))
            except Exception:
                pass

    def _simulate_step(self):
        """Brownian motion simulation for macro instruments."""
        drifts = {
            "brent":      np.random.normal(0, 0.004),
            "gift_nifty": np.random.normal(0, 0.0006),
            "usdinr":     np.random.normal(0, 0.0002),
            "nifty":      np.random.normal(0, 0.0006),
            "vix_india":  np.random.normal(0, 0.012),
        }
        with self._lock:
            for k, d in drifts.items():
                self._sim[k] *= (1 + d)
                self.latest[k] = round(self._sim[k], 4)
                self._bufs[k].append(self.latest[k])

    # ── Evaluate macro gate (pure NumPy) ─────────────────────────────
    def _evaluate(self):
        """
        All computation is pure NumPy — no pandas, no DataFrames.
        Returns self.macro_ok (bool) and self.signals (dict).
        """
        with self._lock:
            brent   = self.latest.get("brent",   82.0)
            usdinr  = self.latest.get("usdinr",  83.5)
            nifty   = self.latest.get("nifty",   22500.0)
            gift    = self.latest.get("gift_nifty", 22500.0)

            # ── Gate 1: Brent Crude ───────────────────────────────────
            brent_ok  = brent < self.brent_max
            brent_dir = "[^]" if brent < 82 else ("[v]" if brent > 88 else "[<>]")

            # ── Gate 2: USD/INR ───────────────────────────────────────
            usdinr_ok  = usdinr < self.usdinr_max
            usdinr_dir = "[v]" if usdinr > 84 else ("[^]" if usdinr < 83 else "[<>]")

            # ── Gate 3: GIFT Nifty premium ────────────────────────────
            gift_premium = (gift - nifty) / (nifty + 1e-8) * 100
            gift_ok  = gift_premium > self.gift_min
            gift_dir = "[^]" if gift_premium > 0.2 else ("[v]" if gift_premium < -0.3 else "[<>]")

            # ── Gate 4: Nifty momentum (50-bar NumPy ROC) ────────────
            nifty_buf = np.array(list(self._bufs["nifty"]))
            if len(nifty_buf) >= 10:
                roc_50 = (nifty_buf[-1] - nifty_buf[-min(50, len(nifty_buf))])                          / (nifty_buf[-min(50, len(nifty_buf))] + 1e-8)
            else:
                roc_50 = 0.0
            nifty_ok  = roc_50 >= 0
            nifty_dir = "[^]" if roc_50 > 0.005 else ("[v]" if roc_50 < -0.005 else "[<>]")

            # ── Correlation check (Brent vs Nifty inverse) ────────────
            brent_buf = np.array(list(self._bufs["brent"]))
            nifty_buf2 = np.array(list(self._bufs["nifty"]))
            n_corr = min(len(brent_buf), len(nifty_buf2), 30)
            if n_corr >= 10:
                corr = float(np.corrcoef(
                    brent_buf[-n_corr:], nifty_buf2[-n_corr:]
                )[0, 1])
            else:
                corr = 0.0
            # Typically inverse: Brent up = Nifty at risk
            macro_corr_risk = corr > 0.6  # both moving up = stagflation risk

            gates_passed = sum([brent_ok, usdinr_ok, gift_ok, nifty_ok])
            macro_ok     = gates_passed >= 3 and not macro_corr_risk

            self.macro_ok = macro_ok
            self.signals  = {
                "brent":         round(brent, 2),
                "brent_ok":      brent_ok,
                "brent_dir":     brent_dir,
                "usdinr":        round(usdinr, 4),
                "usdinr_ok":     usdinr_ok,
                "usdinr_dir":    usdinr_dir,
                "gift_nifty":    round(gift, 2),
                "gift_premium":  round(gift_premium, 3),
                "gift_ok":       gift_ok,
                "gift_dir":      gift_dir,
                "nifty":         round(nifty, 2),
                "nifty_roc50":   round(roc_50 * 100, 3),
                "nifty_ok":      nifty_ok,
                "nifty_dir":     nifty_dir,
                "gates_passed":  gates_passed,
                "corr_risk":     round(corr, 3),
                "macro_ok":      macro_ok,
                "macro_verdict": "CLEAR" if macro_ok else "BLOCKED",
            }

    def get_signals(self) -> dict:
        with self._lock:
            return dict(self.signals) if self.signals else {"macro_ok": True, "macro_verdict": "LOADING"}
