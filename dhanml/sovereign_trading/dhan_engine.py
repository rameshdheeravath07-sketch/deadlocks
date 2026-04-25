"""
╔══════════════════════════════════════════════════════╗
║  DHAN ENGINE — DhanHQ v2.0 WebSocket + REST Layer    ║
║  Strict compliance: string exchange constants,       ║
║  marketfeed.Full, version='v2'                       ║
╚══════════════════════════════════════════════════════╝
"""
import threading
import time
import logging
import random
from collections import defaultdict, deque
from datetime import datetime
from typing import Dict, List, Optional

import numpy as np

logger = logging.getLogger(__name__)

# ── Try importing DhanHQ; fall to simulation if unavailable ──────
try:
    from dhanhq import dhanhq, marketfeed
    DHAN_AVAILABLE = True
    logger.info("DhanHQ SDK loaded successfully.")
except ImportError:
    DHAN_AVAILABLE = False
    logger.warning("DhanHQ SDK not found — running in SIMULATION mode.")


class DhanEngine:
    """
    Manages DhanHQ v2.0 WebSocket subscriptions and REST calls.
    Exchange constants are ALWAYS string literals per v2.0 spec:
        "NSE_EQ"  — NSE Cash Equities
        "NSE_FNO" — NSE Futures & Options
        "BSE_EQ"  — BSE Cash Equities
    Subscription mode: marketfeed.Full (tick + depth + OI)
    """

    # ── DhanHQ v2.0 Exchange String Constants ────────────────────
    NSE_EQ:  str = "NSE_EQ"
    NSE_FNO: str = "NSE_FNO"
    BSE_EQ:  str = "BSE_EQ"

    # ── Tick buffer per security ─────────────────────────────────
    TICK_BUFFER_SIZE: int = 500

    def __init__(self, client_id: str, access_token: str,
                 sector_leaders: dict, fno_watchlist: list):
        self.client_id    = client_id
        self.access_token = access_token
        self.sector_map   = sector_leaders
        self.fno_list     = fno_watchlist

        # Live tick store: security_id → deque of ticks
        self.tick_store: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=self.TICK_BUFFER_SIZE)
        )

        # Sector momentum: sector → momentum score [-1, 1]
        self.sector_momentum: Dict[str, float] = {s: 0.0 for s in sector_leaders}

        # Latest snapshot per security
        self.latest_quote: Dict[str, dict] = {}

        self._dhan = None
        self._ws_thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.RLock()

        # Simulation state
        self._sim_prices: Dict[str, float] = {}
        self._last_sim_update = 0.0

        if DHAN_AVAILABLE and client_id and access_token:
            self._init_dhan_client()
        else:
            logger.warning("DhanEngine: SIMULATION mode active.")
            self._bootstrap_sim_prices()

    # ──────────────────────────────────────────────────────────────
    #  Initialisation
    # ──────────────────────────────────────────────────────────────
    def _init_dhan_client(self):
        try:
            self._dhan = dhanhq(self.client_id, self.access_token)
            logger.info("DhanHQ REST client initialised.")
        except Exception as e:
            logger.error(f"DhanHQ init error: {e}")

    def _bootstrap_sim_prices(self):
        """Seed realistic starting prices for simulation."""
        seeds = {
            "13": 22500.0, "25": 48200.0, "2475": 2940.0,
            "11536": 3820.0, "10604": 1540.0, "1333": 1680.0,
            "4963": 1210.0, "3045": 830.0, "317": 6950.0, "1343": 1190.0,
        }
        for sector, ids in self.sector_map.items():
            for sid in ids:
                seeds.setdefault(sid, random.uniform(200, 3000))
        self._sim_prices = seeds

    # ──────────────────────────────────────────────────────────────
    #  WebSocket — Start / Stop
    # ──────────────────────────────────────────────────────────────
    def start_feed(self):
        """Start WebSocket feed in a daemon thread."""
        self._running = True
        if DHAN_AVAILABLE and self._dhan:
            self._ws_thread = threading.Thread(
                target=self._run_marketfeed, daemon=True, name="dhan-ws"
            )
        else:
            self._ws_thread = threading.Thread(
                target=self._run_simulation, daemon=True, name="dhan-sim"
            )
        self._ws_thread.start()
        logger.info("DhanEngine feed started.")

    def stop_feed(self):
        self._running = False
        logger.info("DhanEngine feed stopped.")

    # ──────────────────────────────────────────────────────────────
    #  Live WebSocket (DhanHQ v2.0 compliant)
    # ──────────────────────────────────────────────────────────────
    def _run_marketfeed(self):
        """
        Constructs subscription list using ONLY string exchange constants.
        Uses marketfeed.Full mode and version='v2'.
        """
        # Build instrument list: (exchange_str, security_id_str, feed_type)
        instruments = []
        for item in self.fno_list:
            # v2.0: exchange must be a string constant, not an int
            instruments.append((
                item["exchange"],          # "NSE_FNO"  ← string literal
                str(item["security_id"]),  # security_id as string
                marketfeed.Full            # Full tick data incl. OI & depth
            ))
        # Add sector leaders on NSE_EQ
        for sid_list in self.sector_map.values():
            for sid in sid_list:
                instruments.append((self.NSE_EQ, str(sid), marketfeed.Full))

        try:
            feed = marketfeed.DhanFeed(
                client_id=self.client_id,
                access_token=self.access_token,
                instruments=instruments,
                version="v2",            # ← DhanHQ v2.0 mandatory
                on_ticks=self._on_tick,
            )
            feed.run_forever()
        except Exception as e:
            logger.error(f"MarketFeed error: {e}. Falling to simulation.")
            self._run_simulation()

    def _on_tick(self, tick: dict):
        """Callback fired by DhanHQ WebSocket on each tick."""
        sid = str(tick.get("security_id", ""))
        if not sid:
            return
        with self._lock:
            enriched = {
                "security_id": sid,
                "ltp":         float(tick.get("LTP", 0)),
                "volume":      int(tick.get("volume", 0)),
                "oi":          int(tick.get("OI", 0)),
                "bid":         float(tick.get("best_bid_price", 0)),
                "ask":         float(tick.get("best_ask_price", 0)),
                "timestamp":   datetime.now().isoformat(),
            }
            self.tick_store[sid].append(enriched)
            self.latest_quote[sid] = enriched
        self._update_sector_momentum(sid)

    # ──────────────────────────────────────────────────────────────
    #  Simulation Mode
    # ──────────────────────────────────────────────────────────────
    def _run_simulation(self):
        """GBM-style price simulation with correlated sector moves."""
        while self._running:
            now = time.time()
            if now - self._last_sim_update < 0.5:
                time.sleep(0.1)
                continue
            self._last_sim_update = now

            sector_shock = {s: np.random.normal(0, 0.0003)
                            for s in self.sector_map}

            with self._lock:
                for sid, price in list(self._sim_prices.items()):
                    sector = self._sid_to_sector(sid)
                    shock  = sector_shock.get(sector, 0)
                    drift  = np.random.normal(shock, 0.0008)
                    new_price = max(price * (1 + drift), 0.01)
                    self._sim_prices[sid] = new_price
                    tick = {
                        "security_id": sid,
                        "ltp":    round(new_price, 2),
                        "volume": random.randint(1000, 50000),
                        "oi":     random.randint(10000, 500000),
                        "bid":    round(new_price * 0.9998, 2),
                        "ask":    round(new_price * 1.0002, 2),
                        "timestamp": datetime.now().isoformat(),
                    }
                    self.tick_store[sid].append(tick)
                    self.latest_quote[sid] = tick
                    self._update_sector_momentum(sid)
            time.sleep(0.5)

    def _sid_to_sector(self, sid: str) -> str:
        for sector, ids in self.sector_map.items():
            if sid in ids:
                return sector
        return "Unknown"

    # ──────────────────────────────────────────────────────────────
    #  Sector Momentum Aggregation
    # ──────────────────────────────────────────────────────────────
    def _update_sector_momentum(self, sid: str):
        """
        Real-time sectoral momentum = average ROC of last N ticks
        across all sector constituents, normalised to [-1, 1].
        """
        sector = self._sid_to_sector(sid)
        if sector == "Unknown":
            return

        scores = []
        for s in self.sector_map[sector]:
            ticks = list(self.tick_store[s])
            if len(ticks) < 5:
                continue
            prices = [t["ltp"] for t in ticks[-20:]]
            if prices[0] == 0:
                continue
            roc = (prices[-1] - prices[0]) / prices[0]
            scores.append(roc)

        if scores:
            raw = float(np.mean(scores))
            # Soft-clip to [-1, 1] via tanh-scaling
            self.sector_momentum[sector] = float(np.tanh(raw * 200))

    def get_sector_heatmap(self) -> List[dict]:
        """Return sorted sector momentum list for UI heatmap."""
        with self._lock:
            return sorted(
                [{"sector": k, "momentum": round(v, 4)}
                 for k, v in self.sector_momentum.items()],
                key=lambda x: x["momentum"], reverse=True
            )

    def get_ohlcv_array(self, security_id: str,
                         n_bars: int = 100) -> np.ndarray:
        """
        Returns (n_bars, 5) OHLCV numpy array from tick buffer.
        Used by ML engine as feature matrix.
        """
        ticks = list(self.tick_store[str(security_id)])
        if len(ticks) < 2:
            return np.zeros((n_bars, 5))

        prices = np.array([t["ltp"]    for t in ticks])
        vols   = np.array([t["volume"] for t in ticks])

        # Resample to bars (each bar = 1 tick window chunk)
        bar_size = max(1, len(prices) // n_bars)
        n = min(n_bars, len(prices) // bar_size)
        ohlcv = np.zeros((n, 5))
        for i in range(n):
            chunk = prices[i*bar_size:(i+1)*bar_size]
            vchnk = vols[i*bar_size:(i+1)*bar_size]
            ohlcv[i] = [chunk[0], chunk.max(), chunk.min(),
                        chunk[-1], vchnk.sum()]
        return ohlcv

    def get_fno_snapshot(self) -> List[dict]:
        """Latest quote for each FnO instrument."""
        with self._lock:
            result = []
            for item in self.fno_list:
                sid = str(item["security_id"])
                q = self.latest_quote.get(sid, {})
                result.append({
                    "symbol":    item["symbol"],
                    "security_id": sid,
                    "exchange":  item["exchange"],
                    "ltp":       q.get("ltp", 0.0),
                    "volume":    q.get("volume", 0),
                    "oi":        q.get("oi", 0),
                    "timestamp": q.get("timestamp", "—"),
                })
            return result
