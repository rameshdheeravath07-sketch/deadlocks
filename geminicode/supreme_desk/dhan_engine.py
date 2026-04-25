"""
╔══════════════════════════════════════════════════════════╗
║  DHAN ENGINE — DhanHQ v2.0 Compliant WebSocket Layer     ║
║  String exchange constants | marketfeed.Full | v2        ║
╚══════════════════════════════════════════════════════════╝
"""
import threading, time, logging, random
from collections import defaultdict, deque
from datetime import datetime
from typing import Dict, List, Optional
import numpy as np

logger = logging.getLogger(__name__)

try:
    from dhanhq import dhanhq, marketfeed
    DHAN_SDK = True
except ImportError:
    DHAN_SDK = False
    logger.warning("DhanHQ SDK not found — SIMULATION mode active.")


class DhanEngine:
    """
    DhanHQ v2.0 compliant engine.
    Exchange constants MUST be string literals:
        "NSE_EQ"  — NSE Cash Equity
        "NSE_FNO" — NSE Futures & Options
        "BSE_EQ"  — BSE Cash Equity
    WebSocket: marketfeed.Full, version="v2"
    """

    # ── v2.0 String Exchange Constants ───────────────────────────────
    NSE_EQ:  str = "NSE_EQ"
    NSE_FNO: str = "NSE_FNO"
    BSE_EQ:  str = "BSE_EQ"

    TICK_BUF = 600   # ~10 min of 1-s ticks per symbol

    def __init__(self, client_id: str, access_token: str,
                 sector_map: dict, fno_list: list):
        self.client_id    = client_id
        self.access_token = access_token
        self.sector_map   = sector_map
        self.fno_list     = fno_list

        self.tick_store:    Dict[str, deque] = defaultdict(lambda: deque(maxlen=self.TICK_BUF))
        self.latest_quote:  Dict[str, dict]  = {}
        self.sector_mom:    Dict[str, float] = {s: 0.0 for s in sector_map}

        self._dhan    = None
        self._running = False
        self._lock    = threading.RLock()
        self._sim_prices: Dict[str, float] = {}
        self._last_sim_ts = 0.0

        if DHAN_SDK and client_id and access_token:
            try:
                self._dhan = dhanhq(client_id, access_token)
                logger.info("DhanHQ REST client ready.")
            except Exception as e:
                logger.error("DhanHQ init: %s", e)
        else:
            self._seed_sim()

    # ── Simulation seed ───────────────────────────────────────────────
    def _seed_sim(self):
        base = {"13":22500,"25":48200,"2475":2940,"11536":3820,"10604":1540,
                "1333":1680,"4963":1210,"3045":830,"317":6950,"1343":1190,
                "3787":480,"1922":138}
        self._sim_prices = {**base}
        for ids in self.sector_map.values():
            for sid in ids:
                self._sim_prices.setdefault(sid, random.uniform(150, 3500))

    # ── Start / Stop ──────────────────────────────────────────────────
    def start(self):
        self._running = True
        target = self._live_feed if (DHAN_SDK and self._dhan) else self._sim_feed
        threading.Thread(target=target, daemon=True, name="dhan-feed").start()
        logger.info("DhanEngine started (%s).",
                    "LIVE" if self._dhan else "SIM")

    def stop(self):
        self._running = False

    # ── Live WebSocket (DhanHQ v2.0) ──────────────────────────────────
    def _live_feed(self):
        instruments = []
        for item in self.fno_list:
            # Exchange: string constant, NOT integer
            instruments.append((item["exchange"],
                                 str(item["security_id"]),
                                 marketfeed.Full))
        for ids in self.sector_map.values():
            for sid in ids:
                instruments.append((self.NSE_EQ, str(sid), marketfeed.Full))
        try:
            feed = marketfeed.DhanFeed(
                client_id=self.client_id,
                access_token=self.access_token,
                instruments=instruments,
                version="v2",            # mandatory for v2.0
                on_ticks=self._on_tick,
            )
            feed.run_forever()
        except Exception as e:
            logger.error("LiveFeed error: %s — falling to SIM.", e)
            self._sim_feed()

    def _on_tick(self, tick: dict):
        sid = str(tick.get("security_id", ""))
        if not sid: return
        t = {
            "sid":  sid,
            "ltp":  float(tick.get("LTP", 0)),
            "vol":  int(tick.get("volume", 0)),
            "oi":   int(tick.get("OI", 0)),
            "bid":  float(tick.get("best_bid_price", 0)),
            "ask":  float(tick.get("best_ask_price", 0)),
            "ts":   datetime.now().isoformat(),
        }
        with self._lock:
            self.tick_store[sid].append(t)
            self.latest_quote[sid] = t
        self._calc_sector_mom(sid)

    # ── Simulation feed (correlated GBM per sector) ───────────────────
    def _sim_feed(self):
        while self._running:
            if time.time() - self._last_sim_ts < 0.4:
                time.sleep(0.05); continue
            self._last_sim_ts = time.time()
            sector_shock = {s: np.random.normal(0, 0.00035) for s in self.sector_map}
            with self._lock:
                for sid, px in list(self._sim_prices.items()):
                    shock = sector_shock.get(self._sid_sector(sid), 0)
                    drift = np.random.normal(shock, 0.0009)
                    new_px = max(px * (1 + drift), 1.0)
                    self._sim_prices[sid] = new_px
                    t = {
                        "sid":  sid,
                        "ltp":  round(new_px, 2),
                        "vol":  random.randint(500, 80000),
                        "oi":   random.randint(5000, 600000),
                        "bid":  round(new_px * 0.9997, 2),
                        "ask":  round(new_px * 1.0003, 2),
                        "ts":   datetime.now().isoformat(),
                    }
                    self.tick_store[sid].append(t)
                    self.latest_quote[sid] = t
                    self._calc_sector_mom(sid)
            time.sleep(0.4)

    # ── Sector Momentum ───────────────────────────────────────────────
    def _sid_sector(self, sid: str) -> str:
        for s, ids in self.sector_map.items():
            if sid in ids: return s
        return "Other"

    def _calc_sector_mom(self, sid: str):
        sector = self._sid_sector(sid)
        if sector == "Other": return
        scores = []
        for s in self.sector_map[sector]:
            buf = list(self.tick_store[s])
            if len(buf) < 6: continue
            prices = [b["ltp"] for b in buf[-30:]]
            if prices[0] == 0: continue
            scores.append((prices[-1] - prices[0]) / prices[0])
        if scores:
            self.sector_mom[sector] = float(np.tanh(np.mean(scores) * 250))

    # ── Public data accessors ─────────────────────────────────────────
    def ohlcv(self, security_id: str, n: int = 120) -> np.ndarray:
        """Returns (n, 5) OHLCV numpy array from tick buffer. Zero DataFrames."""
        ticks = list(self.tick_store[str(security_id)])
        if len(ticks) < 4:
            return np.zeros((n, 5))
        prices = np.array([t["ltp"] for t in ticks], dtype=np.float64)
        vols   = np.array([t["vol"] for t in ticks], dtype=np.float64)
        bar_sz = max(1, len(prices) // n)
        rows   = min(n, len(prices) // bar_sz)
        out    = np.zeros((rows, 5))
        for i in range(rows):
            sl = slice(i * bar_sz, (i + 1) * bar_sz)
            pc, vc = prices[sl], vols[sl]
            out[i] = [pc[0], pc.max(), pc.min(), pc[-1], vc.sum()]
        return out

    def snapshot(self, security_id: str) -> dict:
        return self.latest_quote.get(str(security_id), {})

    def fno_snapshots(self) -> List[dict]:
        with self._lock:
            return [{**item,
                     "ltp": self.latest_quote.get(str(item["security_id"]),{}).get("ltp", 0.0),
                     "vol": self.latest_quote.get(str(item["security_id"]),{}).get("vol", 0),
                     "oi":  self.latest_quote.get(str(item["security_id"]),{}).get("oi",  0),
                     } for item in self.fno_list]

    def sector_heatmap(self) -> List[dict]:
        with self._lock:
            return sorted([{"sector": k, "momentum": round(v, 4)}
                           for k, v in self.sector_mom.items()],
                          key=lambda x: x["momentum"], reverse=True)
