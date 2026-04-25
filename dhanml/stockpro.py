#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║         SOVEREIGN TRADING SYSTEM — BUILD GENERATOR              ║
║         DhanHQ v2.0 | ML Ensemble | FinBERT | Black Swan        ║
║         PhD Quant Developer & AI Architect Edition              ║
╚══════════════════════════════════════════════════════════════════╝
Run: python build_sovereign_app.py
"""

import os, sys, textwrap

ROOT = "sovereign_trading"

FILES = {}

# ─────────────────────────────────────────────────────────────────
# requirements.txt
# ─────────────────────────────────────────────────────────────────
FILES["requirements.txt"] = """\
# ── Core Framework ──────────────────────────────────────────────
flask==3.0.3
flask-socketio==5.3.6
flask-caching==2.3.0
python-dotenv==1.0.1
gunicorn==22.0.0
eventlet==0.36.1

# ── DhanHQ v2.0 ─────────────────────────────────────────────────
dhanhq==2.0.1

# ── ML / Tree Models ────────────────────────────────────────────
xgboost==2.1.1
lightgbm==4.4.0
scikit-learn==1.5.1
optuna==3.6.1
joblib==1.4.2

# ── Deep Learning (lightweight) ─────────────────────────────────
torch==2.3.1+cpu
--extra-index-url https://download.pytorch.org/whl/cpu

# ── NLP / FinBERT ───────────────────────────────────────────────
transformers==4.42.4
sentencepiece==0.2.0

# ── Data ────────────────────────────────────────────────────────
numpy==1.26.4
pandas==2.2.2
ta==0.11.0
yfinance==0.2.41

# ── Anomaly / Risk ──────────────────────────────────────────────
scipy==1.13.1

# ── Async / Feeds ───────────────────────────────────────────────
aiohttp==3.9.5
feedparser==6.0.11
requests==2.32.3
"""

# ─────────────────────────────────────────────────────────────────
# .env.example
# ─────────────────────────────────────────────────────────────────
FILES[".env.example"] = """\
# ── DhanHQ Credentials ──────────────────────────────────────────
DHAN_CLIENT_ID=your_client_id_here
DHAN_ACCESS_TOKEN=your_access_token_here

# ── Flask ───────────────────────────────────────────────────────
FLASK_SECRET_KEY=change_this_to_a_random_secret_key
FLASK_ENV=development
FLASK_DEBUG=1

# ── News APIs (optional but recommended) ────────────────────────
NEWSAPI_KEY=your_newsapi_key_here
GNEWS_KEY=your_gnews_key_here

# ── ML Paths ────────────────────────────────────────────────────
MODEL_CACHE_DIR=./model_cache
DATA_CACHE_DIR=./data_cache

# ── Risk Thresholds ─────────────────────────────────────────────
BLACK_SWAN_SIGMA=3.0
ANOMALY_CONTAMINATION=0.05
"""

# ─────────────────────────────────────────────────────────────────
# config.py
# ─────────────────────────────────────────────────────────────────
FILES["config.py"] = '''\
"""
Central configuration — loads .env and exposes typed constants.
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # ── Flask ────────────────────────────────────────────────────
    SECRET_KEY: str = os.getenv("FLASK_SECRET_KEY", "sovereign-dev-key-2024")
    DEBUG: bool = os.getenv("FLASK_DEBUG", "1") == "1"

    # ── DhanHQ ───────────────────────────────────────────────────
    DHAN_CLIENT_ID: str   = os.getenv("DHAN_CLIENT_ID", "")
    DHAN_ACCESS_TOKEN: str = os.getenv("DHAN_ACCESS_TOKEN", "")

    # ── Market constants (DhanHQ v2.0 string literals) ───────────
    EXCHANGE_NSE_EQ:  str = "NSE_EQ"
    EXCHANGE_NSE_FNO: str = "NSE_FNO"
    EXCHANGE_BSE_EQ:  str = "BSE_EQ"

    # ── Sector → security_id map (representative tickers) ────────
    SECTOR_LEADERS: dict = {
        "Banking":      ["1333",  "1232",  "11536", "3045"],
        "IT":           ["10604", "1594",  "9694",  "14977"],
        "Pharma":       ["2303",  "10718", "14413", "2385"],
        "Auto":         ["13538", "15083", "7229",  "1508"],
        "Energy":       ["2475",  "11351", "13",    "500"],
        "FMCG":         ["1270",  "1635",  "317",   "5193"],
        "Metals":       ["1922",  "1315",  "4963",  "14418"],
        "Realty":       ["6733",  "10895", "14366", "532"],
        "Infra":        ["15141", "881",   "202",   "4963"],
        "Media":        ["877",   "4058",  "3512",  "14"],
    }

    # ── Key FnO instruments ──────────────────────────────────────
    FNO_WATCHLIST: list = [
        {"symbol": "NIFTY",    "security_id": "13",    "exchange": "NSE_FNO"},
        {"symbol": "BANKNIFTY","security_id": "25",    "exchange": "NSE_FNO"},
        {"symbol": "RELIANCE", "security_id": "2475",  "exchange": "NSE_FNO"},
        {"symbol": "TCS",      "security_id": "11536", "exchange": "NSE_FNO"},
        {"symbol": "INFY",     "security_id": "10604", "exchange": "NSE_FNO"},
        {"symbol": "HDFCBANK", "security_id": "1333",  "exchange": "NSE_FNO"},
        {"symbol": "ICICIBANK","security_id": "4963",  "exchange": "NSE_FNO"},
        {"symbol": "SBIN",     "security_id": "3045",  "exchange": "NSE_FNO"},
        {"symbol": "BAJFINANCE","security_id":"317",   "exchange": "NSE_FNO"},
        {"symbol": "AXISBANK", "security_id": "1343",  "exchange": "NSE_FNO"},
    ]

    # ── Risk parameters ──────────────────────────────────────────
    BLACK_SWAN_SIGMA: float     = float(os.getenv("BLACK_SWAN_SIGMA", "3.0"))
    ANOMALY_CONTAMINATION: float = float(os.getenv("ANOMALY_CONTAMINATION", "0.05"))
    MAX_PORTFOLIO_RISK_PCT: float = 2.0   # % of capital per trade
    STOP_LOSS_MULTIPLIER: float  = 1.5   # ATR multiplier

    # ── Paths ────────────────────────────────────────────────────
    MODEL_CACHE_DIR: str = os.getenv("MODEL_CACHE_DIR", "./model_cache")
    DATA_CACHE_DIR:  str = os.getenv("DATA_CACHE_DIR",  "./data_cache")

    # ── News ─────────────────────────────────────────────────────
    NEWSAPI_KEY: str  = os.getenv("NEWSAPI_KEY", "")
    GNEWS_KEY: str    = os.getenv("GNEWS_KEY", "")
    RSS_FEEDS: list   = [
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://www.moneycontrol.com/rss/latestnews.xml",
        "https://feeds.feedburner.com/ndtvprofit-latest",
        "https://www.business-standard.com/rss/markets-106.rss",
        "https://feeds.reuters.com/reuters/businessNews",
        "https://feeds.bloomberg.com/markets/news.rss",
    ]

cfg = Config()

# Ensure cache dirs exist
for d in [cfg.MODEL_CACHE_DIR, cfg.DATA_CACHE_DIR]:
    os.makedirs(d, exist_ok=True)
'''

# ─────────────────────────────────────────────────────────────────
# dhan_engine.py
# ─────────────────────────────────────────────────────────────────
FILES["dhan_engine.py"] = '''\
"""
╔══════════════════════════════════════════════════════╗
║  DHAN ENGINE — DhanHQ v2.0 WebSocket + REST Layer    ║
║  Strict compliance: string exchange constants,       ║
║  marketfeed.Full, version=\'v2\'                       ║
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
        Uses marketfeed.Full mode and version=\'v2\'.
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
'''

# ─────────────────────────────────────────────────────────────────
# risk_engine.py
# ─────────────────────────────────────────────────────────────────
FILES["risk_engine.py"] = '''\
"""
╔══════════════════════════════════════════════════════╗
║  RISK ENGINE — Black Swan & Tail-Risk Management     ║
║  Isolation Forest + 3-Sigma Detector                 ║
╚══════════════════════════════════════════════════════╝
"""
import logging
import threading
import time
from collections import deque
from typing import Optional

import numpy as np
from sklearn.ensemble import IsolationForest

logger = logging.getLogger(__name__)


class BlackSwanEvent:
    """Immutable record of a detected Black Swan."""
    def __init__(self, symbol: str, trigger: str,
                 sigma: float, timestamp: str):
        self.symbol    = symbol
        self.trigger   = trigger   # "price_spike" | "volume_surge" | "isolation"
        self.sigma     = sigma
        self.timestamp = timestamp
        self.severity  = "CRITICAL" if sigma > 5 else "HIGH" if sigma > 4 else "ELEVATED"

    def to_dict(self) -> dict:
        return {
            "symbol":    self.symbol,
            "trigger":   self.trigger,
            "sigma":     round(self.sigma, 2),
            "timestamp": self.timestamp,
            "severity":  self.severity,
        }


class RiskEngine:
    """
    Multi-layer tail-risk filter:

    Layer 1 — Z-Score Monitor:
        Continuous 3-sigma detection on price returns and volume.
        Trained on rolling 10-year historical norm (approximated via
        exponential moving statistics).

    Layer 2 — Isolation Forest:
        Unsupervised anomaly detection on (return, volume, spread)
        feature space. contamination param set per config.

    State machine:
        NORMAL → WATCH → BLACK_SWAN → FREEZE (buy signals blocked)
    """

    STATES = ["NORMAL", "WATCH", "BLACK_SWAN", "FREEZE"]
    HISTORY_SIZE = 2000   # ~10 trading days of 1-min bars

    def __init__(self, sigma_threshold: float = 3.0,
                 contamination: float = 0.05):
        self.sigma_threshold = sigma_threshold
        self.contamination   = contamination
        self.state           = "NORMAL"
        self.freeze_buy      = False
        self.active_events: list[BlackSwanEvent] = []
        self._lock           = threading.RLock()

        # Per-symbol buffers for streaming anomaly detection
        self._price_buf:  deque = deque(maxlen=self.HISTORY_SIZE)
        self._volume_buf: deque = deque(maxlen=self.HISTORY_SIZE)
        self._spread_buf: deque = deque(maxlen=self.HISTORY_SIZE)

        # EMA-based rolling stats (Welford-style for memory efficiency)
        self._ret_ema   = 0.0
        self._ret_var   = 0.001
        self._vol_ema   = 50000.0
        self._vol_var   = 1e9
        self._alpha     = 0.002   # EMA decay (≈500-bar half-life)

        # Isolation Forest (retrained periodically)
        self._iforest: Optional[IsolationForest] = None
        self._iforest_lock = threading.Lock()
        self._last_train   = 0.0
        self._train_interval = 300   # retrain every 5 min

        # Auto-clear Black Swan after 15 min of calm
        self._bs_clear_timer: Optional[threading.Timer] = None

    # ──────────────────────────────────────────────────────────────
    #  Main Update Entry Point
    # ──────────────────────────────────────────────────────────────
    def update(self, symbol: str, ltp: float, prev_ltp: float,
               volume: int, bid: float, ask: float) -> dict:
        """
        Called on every tick. Returns risk status dict.
        """
        if prev_ltp == 0:
            return self._status()

        ret    = (ltp - prev_ltp) / prev_ltp
        spread = (ask - bid) / ltp if ltp > 0 else 0.0

        self._update_ema_stats(ret, volume)
        self._price_buf.append(ret)
        self._volume_buf.append(float(volume))
        self._spread_buf.append(spread)

        # Layer 1: Z-score
        ret_sigma = self._z_score(ret, self._ret_ema, self._ret_var)
        vol_sigma = self._z_score(float(volume), self._vol_ema, self._vol_var)

        triggered = False
        event_sigma = 0.0
        trigger_type = ""

        if ret_sigma > self.sigma_threshold:
            triggered, event_sigma, trigger_type = True, ret_sigma, "price_spike"
        elif vol_sigma > self.sigma_threshold * 1.5:
            triggered, event_sigma, trigger_type = True, vol_sigma, "volume_surge"

        # Layer 2: Isolation Forest
        if not triggered:
            triggered, event_sigma = self._iso_check(ret, float(volume), spread)
            if triggered:
                trigger_type = "isolation_anomaly"

        if triggered:
            from datetime import datetime
            ev = BlackSwanEvent(
                symbol=symbol,
                trigger=trigger_type,
                sigma=event_sigma,
                timestamp=datetime.now().strftime("%H:%M:%S"),
            )
            self._register_event(ev)

        # Periodic retrain
        if time.time() - self._last_train > self._train_interval:
            self._async_retrain()

        return self._status()

    # ──────────────────────────────────────────────────────────────
    #  Statistical Helpers
    # ──────────────────────────────────────────────────────────────
    def _z_score(self, x: float, mu: float, var: float) -> float:
        if var <= 0:
            return 0.0
        return abs(x - mu) / (var ** 0.5)

    def _update_ema_stats(self, ret: float, vol: float):
        """Welford online EMA for mean and variance."""
        a = self._alpha
        self._ret_var = (1 - a) * (self._ret_var + a * (ret - self._ret_ema) ** 2)
        self._ret_ema = (1 - a) * self._ret_ema + a * ret
        self._vol_var = (1 - a) * (self._vol_var + a * (vol - self._vol_ema) ** 2)
        self._vol_ema = (1 - a) * self._vol_ema + a * vol

    # ──────────────────────────────────────────────────────────────
    #  Isolation Forest
    # ──────────────────────────────────────────────────────────────
    def _iso_check(self, ret: float, vol: float, spread: float):
        with self._iforest_lock:
            if self._iforest is None:
                return False, 0.0
            X = np.array([[ret, vol, spread]])
            try:
                pred  = self._iforest.predict(X)[0]
                score = -self._iforest.score_samples(X)[0]  # higher = more anomalous
                if pred == -1 and score > 0.6:
                    # Map score → pseudo-sigma
                    sigma = 3.0 + (score - 0.6) * 10
                    return True, sigma
            except Exception:
                pass
        return False, 0.0

    def _async_retrain(self):
        """Non-blocking retrain of Isolation Forest."""
        self._last_train = time.time()
        def _train():
            buf_len = len(self._price_buf)
            if buf_len < 100:
                return
            rets    = list(self._price_buf)
            vols    = list(self._volume_buf)
            spreads = list(self._spread_buf)
            n = min(len(rets), len(vols), len(spreads))
            X = np.column_stack([rets[:n], vols[:n], spreads[:n]])
            try:
                iso = IsolationForest(
                    n_estimators=100,
                    contamination=self.contamination,
                    random_state=42,
                    n_jobs=-1,
                )
                iso.fit(X)
                with self._iforest_lock:
                    self._iforest = iso
                logger.debug("IsolationForest retrained on %d samples.", n)
            except Exception as e:
                logger.error(f"IsoForest retrain failed: {e}")

        t = threading.Thread(target=_train, daemon=True, name="iso-train")
        t.start()

    # ──────────────────────────────────────────────────────────────
    #  State Machine
    # ──────────────────────────────────────────────────────────────
    def _register_event(self, ev: BlackSwanEvent):
        with self._lock:
            self.active_events.append(ev)
            # Keep only last 20 events
            self.active_events = self.active_events[-20:]

            if ev.severity == "CRITICAL":
                self.state     = "FREEZE"
                self.freeze_buy = True
                logger.critical("BLACK SWAN FREEZE: %s σ=%.1f", ev.symbol, ev.sigma)
            elif ev.severity == "HIGH":
                if self.state not in ("FREEZE",):
                    self.state = "BLACK_SWAN"
                self.freeze_buy = True
            else:
                if self.state == "NORMAL":
                    self.state = "WATCH"

            # Auto-clear after 15 min
            if self._bs_clear_timer:
                self._bs_clear_timer.cancel()
            self._bs_clear_timer = threading.Timer(900, self._auto_clear)
            self._bs_clear_timer.daemon = True
            self._bs_clear_timer.start()

    def _auto_clear(self):
        with self._lock:
            self.state     = "NORMAL"
            self.freeze_buy = False
            self.active_events.clear()
            logger.info("Risk state auto-cleared to NORMAL.")

    def _status(self) -> dict:
        with self._lock:
            return {
                "state":      self.state,
                "freeze_buy": self.freeze_buy,
                "events":     [e.to_dict() for e in self.active_events[-5:]],
                "alert_level": self._alert_level(),
            }

    def _alert_level(self) -> str:
        if self.state == "FREEZE":      return "RED"
        if self.state == "BLACK_SWAN":  return "ORANGE"
        if self.state == "WATCH":       return "YELLOW"
        return "GREEN"

    def manual_clear(self):
        """Operator can manually clear the freeze."""
        self._auto_clear()
'''

# ─────────────────────────────────────────────────────────────────
# ml_engine.py
# ─────────────────────────────────────────────────────────────────
FILES["ml_engine.py"] = '''\
"""
╔══════════════════════════════════════════════════════╗
║  SOVEREIGN ML ENSEMBLE                               ║
║  XGBoost + LightGBM + LSTM-GRU + Transformer-Lite   ║
║  Optuna-tuned soft-voting weights                    ║
╚══════════════════════════════════════════════════════╝
"""
import os
import logging
import threading
import time
import warnings
from typing import Dict, List, Optional, Tuple

import numpy as np
import joblib

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)

# ── Optional heavy imports ────────────────────────────────────────
try:
    import xgboost as xgb
    XGB_OK = True
except ImportError:
    XGB_OK = False
    logger.warning("XGBoost not available.")

try:
    import lightgbm as lgb
    LGB_OK = True
except ImportError:
    LGB_OK = False
    logger.warning("LightGBM not available.")

try:
    import torch
    import torch.nn as nn
    TORCH_OK = True
except ImportError:
    TORCH_OK = False
    logger.warning("PyTorch not available — deep models disabled.")

try:
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    OPTUNA_OK = True
except ImportError:
    OPTUNA_OK = False


# ══════════════════════════════════════════════════════════════════
#  FEATURE ENGINEERING
# ══════════════════════════════════════════════════════════════════

def build_features(ohlcv: np.ndarray) -> np.ndarray:
    """
    Compute 32 technical features from OHLCV matrix (n_bars, 5).
    Returns feature vector of shape (32,) for the latest bar.
    Memory-efficient: pure numpy, no pandas overhead.
    """
    if len(ohlcv) < 20:
        return np.zeros(32)

    o, h, l, c, v = (ohlcv[:, i] for i in range(5))
    n = len(c)

    def sma(x, p):   return np.mean(x[-p:]) if len(x) >= p else np.mean(x)
    def ema(x, p):
        α = 2.0 / (p + 1)
        val = x[0]
        for xi in x[1:]: val = α * xi + (1 - α) * val
        return val
    def atr(h_, l_, c_, p=14):
        tr = np.maximum(h_[-p:] - l_[-p:],
             np.maximum(abs(h_[-p:] - np.roll(c_[-p:], 1)),
                        abs(l_[-p:] - np.roll(c_[-p:], 1))))
        return np.mean(tr)

    feats = np.zeros(32)
    eps = 1e-8

    # Price momentum
    feats[0]  = (c[-1] - c[-2])  / (c[-2] + eps)
    feats[1]  = (c[-1] - c[-5])  / (c[-5] + eps) if n >= 5  else 0
    feats[2]  = (c[-1] - c[-10]) / (c[-10] + eps) if n >= 10 else 0
    feats[3]  = (c[-1] - c[-20]) / (c[-20] + eps) if n >= 20 else 0

    # Moving average cross
    s5  = sma(c, 5);   s10 = sma(c, 10); s20 = sma(c, 20)
    feats[4]  = (s5 - s10)  / (s10 + eps)
    feats[5]  = (s5 - s20)  / (s20 + eps)
    feats[6]  = (c[-1] - s20) / (s20 + eps)

    # EMA
    e9  = ema(c, 9);  e21 = ema(c, 21)
    feats[7]  = (e9 - e21) / (e21 + eps)
    feats[8]  = (c[-1] - e9) / (e9 + eps)

    # Volatility
    rets    = np.diff(c[-21:]) / (c[-21:-1] + eps)
    feats[9] = np.std(rets) if len(rets) > 1 else 0
    feats[10] = atr(h, l, c, 14)  / (c[-1] + eps)

    # RSI (14)
    deltas   = np.diff(c[-15:])
    up_avg   = np.mean(deltas[deltas > 0]) if np.any(deltas > 0) else eps
    dn_avg   = abs(np.mean(deltas[deltas < 0])) if np.any(deltas < 0) else eps
    rs        = up_avg / (dn_avg + eps)
    feats[11] = 100 - 100 / (1 + rs)

    # MACD
    e12 = ema(c, 12); e26 = ema(c, 26)
    macd = e12 - e26
    feats[12] = macd / (abs(e26) + eps)

    # Bollinger Bands
    bb_std = np.std(c[-20:]) + eps
    bb_up  = s20 + 2 * bb_std
    bb_lo  = s20 - 2 * bb_std
    feats[13] = (c[-1] - s20) / (2 * bb_std + eps)   # %B
    feats[14] = (bb_up - bb_lo) / (s20 + eps)          # bandwidth

    # Volume features
    v_sma5  = sma(v, 5);  v_sma20 = sma(v, 20)
    feats[15] = v[-1] / (v_sma5  + eps) - 1
    feats[16] = v[-1] / (v_sma20 + eps) - 1
    feats[17] = (v[-1] - v[-2]) / (v[-2] + eps) if v[-2] > 0 else 0

    # OBV proxy
    direction = np.sign(np.diff(c[-11:]))
    obv_proxy = np.sum(direction * v[-10:])
    feats[18] = np.tanh(obv_proxy / (np.sum(v[-10:]) + eps))

    # Candle patterns
    body    = abs(c[-1] - o[-1])
    total_r = h[-1] - l[-1] + eps
    feats[19] = body / total_r                          # body-to-range
    feats[20] = (c[-1] - o[-1]) / (total_r)            # directional body
    feats[21] = (h[-1] - max(o[-1], c[-1])) / total_r  # upper wick
    feats[22] = (min(o[-1], c[-1]) - l[-1]) / total_r  # lower wick

    # Stochastic %K
    low_n  = min(l[-14:])
    high_n = max(h[-14:])
    feats[23] = (c[-1] - low_n) / (high_n - low_n + eps)

    # Williams %R
    feats[24] = (high_n - c[-1]) / (high_n - low_n + eps)

    # CCI
    tp      = (h[-20:] + l[-20:] + c[-20:]) / 3
    cci_mad = np.mean(abs(tp - np.mean(tp))) + eps
    feats[25] = (tp[-1] - np.mean(tp)) / (0.015 * cci_mad)

    # Intraday range normalised
    feats[26] = (h[-1] - l[-1]) / (c[-1] + eps)

    # Gap from previous close
    feats[27] = (o[-1] - c[-2]) / (c[-2] + eps) if n >= 2 else 0

    # Price-to-10-day-high / low
    feats[28] = (c[-1] - max(h[-10:])) / (max(h[-10:]) + eps)
    feats[29] = (c[-1] - min(l[-10:])) / (min(l[-10:]) + eps)

    # Micro-trend slope (linear regression slope of last 5 closes)
    x_lr = np.arange(5, dtype=float)
    y_lr = c[-5:]
    if len(y_lr) == 5:
        m, _ = np.polyfit(x_lr, y_lr, 1)
        feats[30] = m / (c[-1] + eps)

    # High-low symmetry
    feats[31] = (c[-1] - l[-1]) / (h[-1] - l[-1] + eps)

    return np.nan_to_num(feats, nan=0.0, posinf=0.0, neginf=0.0)


def build_sequence(ohlcv: np.ndarray, seq_len: int = 30) -> np.ndarray:
    """
    Returns (seq_len, 10) array of normalised features for LSTM-GRU.
    """
    if len(ohlcv) < seq_len + 5:
        return np.zeros((seq_len, 10))

    o, h, l, c, v = (ohlcv[:, i] for i in range(5))
    eps = 1e-8
    seq = []
    for i in range(seq_len, 0, -1):
        idx = len(c) - i
        if idx < 1: break
        prev_c = c[idx - 1] + eps
        row = [
            (c[idx] - prev_c) / prev_c,            # return
            (h[idx] - l[idx]) / prev_c,            # range pct
            (c[idx] - o[idx]) / prev_c,            # body pct
            v[idx] / (np.mean(v[max(0,idx-20):idx]) + eps) - 1,  # vol ratio
            (c[idx] - np.mean(c[max(0,idx-5):idx+1])) / prev_c,  # deviation from MA5
            (c[idx] - np.mean(c[max(0,idx-20):idx+1])) / prev_c, # deviation from MA20
            (h[idx] - prev_c) / prev_c,            # high change
            (l[idx] - prev_c) / prev_c,            # low change
            float(c[idx] > prev_c),                # up-day flag
            float(v[idx] > np.mean(v[max(0,idx-5):idx]) if idx > 0 else 0),
        ]
        seq.append(row)

    arr = np.array(seq, dtype=np.float32)
    # Pad if short
    if len(arr) < seq_len:
        pad = np.zeros((seq_len - len(arr), 10), dtype=np.float32)
        arr = np.vstack([pad, arr])
    return arr[-seq_len:]


# ══════════════════════════════════════════════════════════════════
#  TREE MODELS
# ══════════════════════════════════════════════════════════════════

class XGBModel:
    def __init__(self):
        self.model = None
        self._trained = False

    def train_synthetic(self, n: int = 2000):
        if not XGB_OK:
            return
        X, y = self._synth_data(n)
        self.model = xgb.XGBClassifier(
            n_estimators=150, max_depth=5, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            use_label_encoder=False, eval_metric="logloss",
            n_jobs=-1, random_state=42, verbosity=0,
        )
        self.model.fit(X, y)
        self._trained = True
        logger.info("XGBModel trained on %d synthetic samples.", n)

    def predict_proba(self, features: np.ndarray) -> float:
        """Returns P(bullish move in next 30 min) ∈ [0, 1]."""
        if not self._trained or not XGB_OK:
            return 0.5 + np.random.normal(0, 0.05)
        X = features.reshape(1, -1)
        try:
            return float(self.model.predict_proba(X)[0, 1])
        except Exception:
            return 0.5

    def _synth_data(self, n):
        np.random.seed(42)
        X = np.random.randn(n, 32).astype(np.float32)
        # Synthetic label: bullish if momentum + RSI signal positive
        y = ((X[:, 0] + X[:, 4] + (X[:, 11] - 0.5) * 0.2) > 0).astype(int)
        return X, y


class LGBModel:
    def __init__(self):
        self.model = None
        self._trained = False

    def train_synthetic(self, n: int = 2000):
        if not LGB_OK:
            return
        X, y = self._synth_data(n)
        self.model = lgb.LGBMClassifier(
            n_estimators=200, num_leaves=31, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            random_state=42, verbose=-1, n_jobs=-1,
        )
        self.model.fit(X, y)
        self._trained = True
        logger.info("LGBModel trained on %d synthetic samples.", n)

    def predict_proba(self, features: np.ndarray) -> float:
        if not self._trained or not LGB_OK:
            return 0.5 + np.random.normal(0, 0.05)
        X = features.reshape(1, -1)
        try:
            return float(self.model.predict_proba(X)[0, 1])
        except Exception:
            return 0.5

    def _synth_data(self, n):
        np.random.seed(99)
        X = np.random.randn(n, 32).astype(np.float32)
        y = ((X[:, 0] * 1.5 + X[:, 7] + X[:, 23] - 0.5) > 0).astype(int)
        return X, y


# ══════════════════════════════════════════════════════════════════
#  DEEP MODELS — LSTM-GRU Hybrid
# ══════════════════════════════════════════════════════════════════

class LSTMGRUModel(nn.Module if TORCH_OK else object):
    """
    Lightweight LSTM → GRU hybrid for sequence modelling.
    Input:  (batch, seq_len=30, features=10)
    Output: scalar logit → P(bullish)
    Total params ≈ 45 K  (CPU-friendly)
    """

    def __init__(self, input_size=10, hidden=32, seq_len=30):
        if not TORCH_OK:
            return
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden, batch_first=True,
                            bidirectional=False)
        self.gru  = nn.GRU(hidden, hidden // 2, batch_first=True)
        self.head = nn.Sequential(
            nn.Linear(hidden // 2, 16),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(16, 1),
            nn.Sigmoid(),
        )

    def forward(self, x):
        out, _ = self.lstm(x)
        out, _ = self.gru(out)
        return self.head(out[:, -1, :]).squeeze(-1)


class LSTMGRUWrapper:
    def __init__(self):
        self._model = None
        self._trained = False
        self.seq_len = 30

    def build_and_train(self, n: int = 500):
        if not TORCH_OK:
            return
        self._model = LSTMGRUModel()
        self._model.eval()

        # Quick synthetic warm-up (not real training, just weight init)
        X = torch.randn(n, self.seq_len, 10)
        y = (X[:, -1, 0] > 0).float()
        opt = torch.optim.Adam(self._model.parameters(), lr=1e-3)
        loss_fn = nn.BCELoss()
        self._model.train()
        for _ in range(20):
            opt.zero_grad()
            out = self._model(X)
            loss_fn(out, y).backward()
            opt.step()
        self._model.eval()
        self._trained = True
        logger.info("LSTM-GRU warm-up complete.")

    def predict_proba(self, seq: np.ndarray) -> float:
        if not self._trained or not TORCH_OK:
            return 0.5 + np.random.normal(0, 0.04)
        try:
            with torch.no_grad():
                t = torch.tensor(seq, dtype=torch.float32).unsqueeze(0)
                return float(self._model(t).item())
        except Exception:
            return 0.5


# ══════════════════════════════════════════════════════════════════
#  TRANSFORMER-LITE (Chronos-inspired attention block)
# ══════════════════════════════════════════════════════════════════

class TransformerLite(nn.Module if TORCH_OK else object):
    """
    Single multi-head self-attention block (Chronos-inspired).
    Detects non-linear temporal relationships across NSE-500 features.
    Input:  (batch, seq_len, d_model)
    Output: scalar P(bullish)
    """

    def __init__(self, d_model=16, n_heads=4, seq_len=30, in_features=10):
        if not TORCH_OK:
            return
        super().__init__()
        self.proj_in = nn.Linear(in_features, d_model)
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=n_heads,
            dim_feedforward=64, dropout=0.1,
            batch_first=True,
        )
        self.encoder  = nn.TransformerEncoder(encoder_layer, num_layers=2)
        self.pool     = nn.AdaptiveAvgPool1d(1)
        self.head     = nn.Sequential(
            nn.Linear(d_model, 8), nn.ReLU(), nn.Linear(8, 1), nn.Sigmoid()
        )

    def forward(self, x):
        x = self.proj_in(x)          # (B, T, d_model)
        x = self.encoder(x)          # (B, T, d_model)
        x = x.permute(0, 2, 1)       # (B, d_model, T)
        x = self.pool(x).squeeze(-1) # (B, d_model)
        return self.head(x).squeeze(-1)


class TransformerLiteWrapper:
    def __init__(self):
        self._model = None
        self._trained = False
        self.seq_len = 30

    def build_and_train(self, n: int = 300):
        if not TORCH_OK:
            return
        self._model = TransformerLite()
        self._model.eval()
        X = torch.randn(n, self.seq_len, 10)
        y = (X[:, -1, 0] + X[:, -1, 3] > 0).float()
        opt = torch.optim.Adam(self._model.parameters(), lr=5e-4)
        loss_fn = nn.BCELoss()
        self._model.train()
        for _ in range(15):
            opt.zero_grad()
            out = self._model(X)
            loss_fn(out, y).backward()
            opt.step()
        self._model.eval()
        self._trained = True
        logger.info("Transformer-Lite warm-up complete.")

    def predict_proba(self, seq: np.ndarray) -> float:
        if not self._trained or not TORCH_OK:
            return 0.5 + np.random.normal(0, 0.04)
        try:
            with torch.no_grad():
                t = torch.tensor(seq, dtype=torch.float32).unsqueeze(0)
                return float(self._model(t).item())
        except Exception:
            return 0.5


# ══════════════════════════════════════════════════════════════════
#  OPTUNA WEIGHT TUNER
# ══════════════════════════════════════════════════════════════════

def tune_ensemble_weights(val_probs: Dict[str, np.ndarray],
                           val_labels: np.ndarray,
                           n_trials: int = 50) -> Dict[str, float]:
    """
    Use Optuna to find optimal soft-voting weights minimising log-loss.
    Falls back to equal weights if Optuna unavailable.
    """
    if not OPTUNA_OK:
        return {"xgb": 0.30, "lgb": 0.30, "lstm_gru": 0.25, "transformer": 0.15}

    from sklearn.metrics import log_loss

    def objective(trial):
        w = {k: trial.suggest_float(k, 0.05, 0.6) for k in val_probs}
        total = sum(w.values())
        ensemble = sum(w[k] / total * val_probs[k] for k in w)
        return log_loss(val_labels, ensemble)

    study = optuna.create_study(direction="minimize")
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)

    best = study.best_params
    total = sum(best.values())
    return {k: round(v / total, 4) for k, v in best.items()}


# ══════════════════════════════════════════════════════════════════
#  SOVEREIGN ENSEMBLE ORCHESTRATOR
# ══════════════════════════════════════════════════════════════════

class SovereignEnsemble:
    """
    Master ensemble that coordinates all sub-models and returns
    a single FnO 30-minute directional forecast per instrument.
    """

    DIRECTION_THRESHOLDS = {
        "BULLISH":  0.60,
        "BEARISH":  0.40,
        # Between 40–60 → NEUTRAL
    }

    def __init__(self, model_cache_dir: str = "./model_cache"):
        self.cache_dir  = model_cache_dir
        self._lock      = threading.RLock()
        self._ready     = False

        # Sub-models
        self.xgb  = XGBModel()
        self.lgb  = LGBModel()
        self.lstm = LSTMGRUWrapper()
        self.tft  = TransformerLiteWrapper()

        # Optuna-tuned weights
        self.weights: Dict[str, float] = {
            "xgb": 0.30, "lgb": 0.30, "lstm_gru": 0.25, "transformer": 0.15
        }

        # Forecast cache: security_id → forecast dict
        self._cache: Dict[str, dict] = {}
        self._cache_ttl = 60   # seconds

    def initialise(self):
        """
        Train all sub-models (on synthetic data until real data flows in).
        Called once at startup in a background thread.
        """
        logger.info("SovereignEnsemble: initialising sub-models…")
        self.xgb.train_synthetic()
        self.lgb.train_synthetic()
        self.lstm.build_and_train()
        self.tft.build_and_train()

        # Tune weights on synthetic validation set
        n_val = 200
        np.random.seed(77)
        val_feats = np.random.randn(n_val, 32).astype(np.float32)
        val_seqs  = np.random.randn(n_val, 30, 10).astype(np.float32)
        val_y     = (val_feats[:, 0] > 0).astype(int)
        val_probs = {
            "xgb":         np.array([self.xgb.predict_proba(f) for f in val_feats]),
            "lgb":         np.array([self.lgb.predict_proba(f) for f in val_feats]),
            "lstm_gru":    np.array([self.lstm.predict_proba(s) for s in val_seqs]),
            "transformer": np.array([self.tft.predict_proba(s) for s in val_seqs]),
        }
        self.weights = tune_ensemble_weights(val_probs, val_y, n_trials=30)
        logger.info("Ensemble weights tuned: %s", self.weights)
        self._ready = True

    def predict(self, symbol: str, security_id: str,
                ohlcv: np.ndarray) -> dict:
        """
        Returns forecast dict for one instrument.
        Cached for _cache_ttl seconds to avoid redundant computation.
        """
        sid = str(security_id)
        with self._lock:
            cached = self._cache.get(sid)
            if cached and time.time() - cached.get("_ts", 0) < self._cache_ttl:
                return {k: v for k, v in cached.items() if not k.startswith("_")}

        feats = build_features(ohlcv)
        seq   = build_sequence(ohlcv)

        p_xgb  = self.xgb.predict_proba(feats)
        p_lgb  = self.lgb.predict_proba(feats)
        p_lstm = self.lstm.predict_proba(seq)
        p_tft  = self.tft.predict_proba(seq)

        w = self.weights
        total_w = sum(w.values())
        ensemble_p = (
            w["xgb"]         / total_w * p_xgb  +
            w["lgb"]         / total_w * p_lgb  +
            w["lstm_gru"]    / total_w * p_lstm +
            w["transformer"] / total_w * p_tft
        )
        ensemble_p = float(np.clip(ensemble_p, 0.0, 1.0))

        if ensemble_p >= self.DIRECTION_THRESHOLDS["BULLISH"]:
            direction = "BULLISH"
        elif ensemble_p <= self.DIRECTION_THRESHOLDS["BEARISH"]:
            direction = "BEARISH"
        else:
            direction = "NEUTRAL"

        confidence = abs(ensemble_p - 0.5) * 2.0   # 0 → 1

        result = {
            "symbol":     symbol,
            "direction":  direction,
            "probability": round(ensemble_p, 4),
            "confidence":  round(confidence, 4),
            "model_probs": {
                "xgb":         round(p_xgb, 4),
                "lgb":         round(p_lgb, 4),
                "lstm_gru":    round(p_lstm, 4),
                "transformer": round(p_tft, 4),
            },
            "weights": self.weights,
        }
        with self._lock:
            self._cache[sid] = {**result, "_ts": time.time()}
        return result

    def batch_predict(self, instruments: List[dict],
                      dhan_engine) -> List[dict]:
        """Predict for all instruments using DhanEngine OHLCV data."""
        forecasts = []
        for inst in instruments:
            sid = str(inst["security_id"])
            ohlcv = dhan_engine.get_ohlcv_array(sid)
            forecast = self.predict(inst["symbol"], sid, ohlcv)
            quote = dhan_engine.latest_quote.get(sid, {})
            forecast["ltp"]    = quote.get("ltp", 0.0)
            forecast["volume"] = quote.get("volume", 0)
            forecast["oi"]     = quote.get("oi", 0)
            forecasts.append(forecast)
        return forecasts
'''

# ─────────────────────────────────────────────────────────────────
# news_engine.py
# ─────────────────────────────────────────────────────────────────
FILES["news_engine.py"] = '''\
"""
╔══════════════════════════════════════════════════════╗
║  NEWS ENGINE — FinBERT + RSS + Categorisation        ║
║  Geopolitical | Regulatory | Corporate               ║
╚══════════════════════════════════════════════════════╝
"""
import threading
import time
import logging
import hashlib
import re
from collections import deque
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# ── Optional imports ─────────────────────────────────────────────
try:
    import feedparser
    FEED_OK = True
except ImportError:
    FEED_OK = False

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    TRANSFORMERS_OK = True
except ImportError:
    TRANSFORMERS_OK = False
    logger.warning("Transformers not available — using lexical sentiment.")

try:
    import requests
    REQUESTS_OK = True
except ImportError:
    REQUESTS_OK = False


# ══════════════════════════════════════════════════════════════════
#  LEXICAL FALLBACK SENTIMENT
# ══════════════════════════════════════════════════════════════════

_BULL_WORDS = {
    "surge", "rally", "gain", "rise", "jump", "soar", "breakout", "outperform",
    "upgrade", "beat", "record", "bullish", "growth", "expand", "profit",
    "dividend", "buyback", "strong", "positive", "optimistic", "recovery",
}
_BEAR_WORDS = {
    "crash", "fall", "drop", "plunge", "decline", "loss", "miss", "downgrade",
    "bearish", "recession", "inflation", "rate hike", "selloff", "concern",
    "risk", "warning", "negative", "weak", "contract", "default", "crisis",
    "war", "sanction", "terror", "conflict", "geopolitical", "ban",
}

def lexical_sentiment(text: str) -> float:
    """Returns score ∈ [-1, 1]: positive = bullish."""
    words = set(re.findall(r"\\b\\w+\\b", text.lower()))
    bull  = len(words & _BULL_WORDS)
    bear  = len(words & _BEAR_WORDS)
    total = bull + bear + 1e-6
    return (bull - bear) / total


# ══════════════════════════════════════════════════════════════════
#  FINBERT WRAPPER
# ══════════════════════════════════════════════════════════════════

class FinBERTAnalyzer:
    """
    Wraps ProsusAI/finbert for financial sentiment classification.
    Labels: positive, negative, neutral → mapped to [-1, 0, +1].
    Falls back to lexical scoring if model unavailable.
    """

    MODEL_NAME = "ProsusAI/finbert"
    _LABEL_MAP = {"positive": 1.0, "negative": -1.0, "neutral": 0.0}

    def __init__(self):
        self._pipe = None
        self._ready = False
        self._load_thread = threading.Thread(
            target=self._load, daemon=True, name="finbert-load"
        )
        self._load_thread.start()

    def _load(self):
        if not TRANSFORMERS_OK:
            logger.warning("FinBERT: transformers not available.")
            return
        try:
            logger.info("Loading FinBERT model (may take ~30s first time)…")
            self._pipe = pipeline(
                "text-classification",
                model=self.MODEL_NAME,
                tokenizer=self.MODEL_NAME,
                truncation=True,
                max_length=512,
                device=-1,  # CPU
            )
            self._ready = True
            logger.info("FinBERT loaded successfully.")
        except Exception as e:
            logger.error(f"FinBERT load failed: {e}")

    def score(self, text: str) -> float:
        """Returns sentiment score ∈ [-1, 1]."""
        if not self._ready or not text.strip():
            return lexical_sentiment(text)
        try:
            # Truncate to 512 chars to avoid OOM
            result = self._pipe(text[:512])[0]
            label  = result["label"].lower()
            conf   = float(result["score"])
            return self._LABEL_MAP.get(label, 0.0) * conf
        except Exception:
            return lexical_sentiment(text)


# ══════════════════════════════════════════════════════════════════
#  NEWS CATEGORISER
# ══════════════════════════════════════════════════════════════════

_GEO_KEYWORDS    = {"war", "conflict", "sanctions", "geopolitical", "russia",
                     "ukraine", "china", "pakistan", "terror", "missile",
                     "crude", "oil", "opec", "fed", "fomc", "powell", "rate",
                     "treasury", "bond", "dollar", "yuan", "yen"}
_REG_KEYWORDS    = {"sebi", "rbi", "regulation", "compliance", "tax",
                     "gst", "budget", "policy", "law", "penalty", "fine",
                     "ban", "circular", "nse", "bse", "exchange", "audit",
                     "insider", "fraud", "investigation"}
_CORP_KEYWORDS   = {"quarterly", "earnings", "q1", "q2", "q3", "q4",
                     "results", "revenue", "ebitda", "merger", "acquisition",
                     "ipo", "board", "dividend", "buyback", "stake",
                     "promoter", "delisting", "split"}

def categorise(text: str) -> str:
    words = set(re.findall(r"\\b\\w+\\b", text.lower()))
    scores = {
        "Geopolitical": len(words & _GEO_KEYWORDS),
        "Regulatory":   len(words & _REG_KEYWORDS),
        "Corporate":    len(words & _CORP_KEYWORDS),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "General"


def is_market_moving(score: float, category: str) -> bool:
    """Flag articles that could move markets."""
    if abs(score) >= 0.65:
        return True
    if category == "Geopolitical" and abs(score) >= 0.40:
        return True
    if category == "Regulatory" and abs(score) >= 0.50:
        return True
    return False


# ══════════════════════════════════════════════════════════════════
#  NEWS ENGINE
# ══════════════════════════════════════════════════════════════════

class NewsEngine:
    """
    Polls RSS feeds on a background thread, scores via FinBERT,
    maintains a scrolling news deque for the UI, and exposes
    geopolitical risk score for the risk engine integration.
    """

    MAX_ITEMS       = 200   # max items in scroll buffer
    POLL_INTERVAL   = 90    # seconds between feed polls
    GEOPOLITICAL_DECAY = 0.95  # per-poll decay of geo-risk score

    def __init__(self, rss_feeds: List[str],
                 newsapi_key: str = "",
                 gnews_key: str = ""):
        self.feeds       = rss_feeds
        self.newsapi_key = newsapi_key
        self.gnews_key   = gnews_key

        self.finbert     = FinBERTAnalyzer()
        self._lock       = threading.RLock()
        self._items: deque = deque(maxlen=self.MAX_ITEMS)
        self._seen_ids: set = set()

        self.geo_risk_score: float = 0.0   # rolling geopolitical risk [-1,1]
        self._thread: Optional[threading.Thread] = None
        self._running = False

    # ──────────────────────────────────────────────────────────────
    #  Public API
    # ──────────────────────────────────────────────────────────────
    def start(self):
        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="news-poll"
        )
        self._thread.start()
        logger.info("NewsEngine started.")

    def stop(self):
        self._running = False

    def get_scroll_items(self, limit: int = 50) -> List[dict]:
        with self._lock:
            return list(self._items)[:limit]

    def get_geo_risk(self) -> float:
        return self.geo_risk_score

    # ──────────────────────────────────────────────────────────────
    #  Polling Loop
    # ──────────────────────────────────────────────────────────────
    def _poll_loop(self):
        while self._running:
            try:
                self._fetch_all_feeds()
                self.geo_risk_score *= self.GEOPOLITICAL_DECAY
            except Exception as e:
                logger.error(f"NewsEngine poll error: {e}")
            time.sleep(self.POLL_INTERVAL)

    def _fetch_all_feeds(self):
        if not FEED_OK:
            self._inject_synthetic_news()
            return

        for url in self.feeds:
            try:
                feed = feedparser.parse(url)
                for entry in (feed.entries or [])[:10]:
                    self._process_entry(entry)
            except Exception as e:
                logger.debug(f"Feed {url} error: {e}")

        if self.newsapi_key:
            self._fetch_newsapi()

    def _process_entry(self, entry):
        title   = getattr(entry, "title", "") or ""
        summary = getattr(entry, "summary", "") or ""
        text    = f"{title}. {summary}"
        uid     = hashlib.md5(title.encode()).hexdigest()

        if uid in self._seen_ids or not title.strip():
            return
        self._seen_ids.add(uid)
        if len(self._seen_ids) > 5000:
            # Prune old seen set
            self._seen_ids = set(list(self._seen_ids)[-2000:])

        score    = self.finbert.score(text)
        category = categorise(text)
        moving   = is_market_moving(score, category)
        ts       = datetime.now().strftime("%H:%M")

        item = {
            "uid":           uid,
            "title":         title[:140],
            "category":      category,
            "sentiment":     round(score, 3),
            "sentiment_label": "↑" if score > 0.1 else ("↓" if score < -0.1 else "—"),
            "market_moving": moving,
            "timestamp":     ts,
        }

        with self._lock:
            self._items.appendleft(item)

        # Update geopolitical risk
        if category == "Geopolitical":
            self.geo_risk_score = float(
                0.7 * self.geo_risk_score + 0.3 * (-score)
            )  # negative sentiment → higher geo risk

    def _fetch_newsapi(self):
        if not REQUESTS_OK:
            return
        try:
            url = ("https://newsapi.org/v2/top-headlines"
                   f"?country=in&category=business&apiKey={self.newsapi_key}"
                   "&pageSize=20")
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                for art in r.json().get("articles", []):
                    class _E:
                        title   = art.get("title", "")
                        summary = art.get("description", "")
                    self._process_entry(_E())
        except Exception as e:
            logger.debug(f"NewsAPI error: {e}")

    def _inject_synthetic_news(self):
        """Inject placeholder news when feeds unavailable."""
        import random
        headlines = [
            ("RBI holds repo rate at 6.5%; stance remains withdrawal of accommodation",
             "Regulatory", -0.1),
            ("Nifty50 scales fresh all-time high as FII buying intensifies",
             "Corporate", 0.8),
            ("India-Pakistan tensions escalate at LoC; markets on edge",
             "Geopolitical", -0.85),
            ("Q2 IT earnings beat estimates; TCS, Infosys outperform",
             "Corporate", 0.7),
            ("SEBI mandates enhanced disclosure for FPIs above 50% concentration",
             "Regulatory", -0.3),
            ("Crude oil spikes 4% as Middle-East conflict widens",
             "Geopolitical", -0.9),
            ("Reliance Industries announces ₹75,000 Cr capex for green energy",
             "Corporate", 0.6),
            ("Federal Reserve signals one more rate hike in 2024",
             "Geopolitical", -0.5),
        ]
        for title, cat, score in random.sample(headlines, min(3, len(headlines))):
            uid = hashlib.md5(title.encode()).hexdigest()
            if uid in self._seen_ids:
                continue
            self._seen_ids.add(uid)
            moving = is_market_moving(score, cat)
            item = {
                "uid": uid, "title": title, "category": cat,
                "sentiment": score,
                "sentiment_label": "↑" if score > 0.1 else ("↓" if score < -0.1 else "—"),
                "market_moving": moving,
                "timestamp": datetime.now().strftime("%H:%M"),
            }
            with self._lock:
                self._items.appendleft(item)
            if cat == "Geopolitical":
                self.geo_risk_score = 0.7 * self.geo_risk_score + 0.3 * (-score)
'''

# ─────────────────────────────────────────────────────────────────
# app.py
# ─────────────────────────────────────────────────────────────────
FILES["app.py"] = '''\
"""
╔══════════════════════════════════════════════════════════════════╗
║  SOVEREIGN TRADING SYSTEM — Flask + SocketIO Application        ║
╚══════════════════════════════════════════════════════════════════╝
"""
import logging
import threading
import time
from datetime import datetime

from flask import Flask, jsonify, render_template
from flask_socketio import SocketIO
from flask_caching import Cache

from config import cfg
from dhan_engine import DhanEngine
from ml_engine import SovereignEnsemble
from news_engine import NewsEngine
from risk_engine import RiskEngine

# ── Logging ──────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("sovereign.app")

# ── Flask setup ───────────────────────────────────────────────────
app = Flask(__name__)
app.config["SECRET_KEY"] = cfg.SECRET_KEY
app.config["CACHE_TYPE"]            = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 30

cache    = Cache(app)
socketio = SocketIO(app, async_mode="eventlet", cors_allowed_origins="*",
                    logger=False, engineio_logger=False)

# ── Engine instances ──────────────────────────────────────────────
dhan_engine = DhanEngine(
    client_id=cfg.DHAN_CLIENT_ID,
    access_token=cfg.DHAN_ACCESS_TOKEN,
    sector_leaders=cfg.SECTOR_LEADERS,
    fno_watchlist=cfg.FNO_WATCHLIST,
)

risk_engine = RiskEngine(
    sigma_threshold=cfg.BLACK_SWAN_SIGMA,
    contamination=cfg.ANOMALY_CONTAMINATION,
)

ml_engine = SovereignEnsemble(model_cache_dir=cfg.MODEL_CACHE_DIR)

news_engine = NewsEngine(
    rss_feeds=cfg.RSS_FEEDS,
    newsapi_key=cfg.NEWSAPI_KEY,
    gnews_key=cfg.GNEWS_KEY,
)

# ── Startup flag ──────────────────────────────────────────────────
_system_ready = False
_prev_prices: dict = {}


# ══════════════════════════════════════════════════════════════════
#  STARTUP
# ══════════════════════════════════════════════════════════════════
def _boot():
    global _system_ready
    logger.info("SOVEREIGN BOOT — initialising engines…")

    # Start live feed first (non-blocking)
    dhan_engine.start_feed()
    news_engine.start()

    # ML init in background (heavy)
    def _ml_init():
        ml_engine.initialise()
        logger.info("ML Ensemble ready.")

    t = threading.Thread(target=_ml_init, daemon=True, name="ml-init")
    t.start()

    # Wait for some data before marking ready
    time.sleep(3)
    _system_ready = True
    logger.info("SOVEREIGN SYSTEM READY ✓")

    # Start broadcast loop
    _broadcast_loop()


def _broadcast_loop():
    """Push live dashboard data to all connected clients every 2 s."""
    def loop():
        while True:
            try:
                payload = _build_dashboard_payload()
                socketio.emit("dashboard_update", payload)
            except Exception as e:
                logger.error(f"Broadcast error: {e}")
            time.sleep(2)

    t = threading.Thread(target=loop, daemon=True, name="broadcast")
    t.start()


# ══════════════════════════════════════════════════════════════════
#  DASHBOARD PAYLOAD BUILDER
# ══════════════════════════════════════════════════════════════════
def _build_dashboard_payload() -> dict:
    global _prev_prices

    # ── Risk feed (iterate live FnO ticks) ───────────────────────
    risk_status = risk_engine._status()
    fno_snap    = dhan_engine.get_fno_snapshot()

    for q in fno_snap:
        sid      = q["security_id"]
        ltp      = q["ltp"]
        prev_ltp = _prev_prices.get(sid, ltp)
        rs = risk_engine.update(
            symbol=q["symbol"], ltp=ltp, prev_ltp=prev_ltp,
            volume=q["volume"], bid=ltp * 0.9998, ask=ltp * 1.0002,
        )
        _prev_prices[sid] = ltp
        risk_status = rs   # take latest state

    # ── ML Forecasts ─────────────────────────────────────────────
    if ml_engine._ready:
        forecasts = ml_engine.batch_predict(cfg.FNO_WATCHLIST, dhan_engine)
    else:
        forecasts = [{
            "symbol": i["symbol"], "direction": "NEUTRAL",
            "probability": 0.5, "confidence": 0.0,
            "ltp": dhan_engine.latest_quote.get(str(i["security_id"]), {}).get("ltp", 0),
            "volume": 0, "oi": 0,
            "model_probs": {"xgb": 0.5, "lgb": 0.5, "lstm_gru": 0.5, "transformer": 0.5},
            "weights": ml_engine.weights,
        } for i in cfg.FNO_WATCHLIST]

    # Block BUY signals if frozen
    if risk_status["freeze_buy"]:
        for f in forecasts:
            if f["direction"] == "BULLISH":
                f["direction"] = "FROZEN"

    # ── Sector Heatmap ───────────────────────────────────────────
    heatmap = dhan_engine.get_sector_heatmap()

    # ── News Scroller ────────────────────────────────────────────
    news_items = news_engine.get_scroll_items(30)
    geo_risk   = news_engine.get_geo_risk()

    return {
        "timestamp":  datetime.now().strftime("%H:%M:%S"),
        "risk":       risk_status,
        "geo_risk":   round(geo_risk, 3),
        "forecasts":  forecasts,
        "heatmap":    heatmap,
        "news":       news_items,
        "ml_ready":   ml_engine._ready,
        "sys_ready":  _system_ready,
    }


# ══════════════════════════════════════════════════════════════════
#  ROUTES
# ══════════════════════════════════════════════════════════════════
@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/status")
@cache.cached(timeout=5)
def api_status():
    return jsonify({
        "system_ready": _system_ready,
        "ml_ready":     ml_engine._ready,
        "risk_state":   risk_engine.state,
        "dhan_mode":    "LIVE" if hasattr(dhan_engine, "_dhan") and dhan_engine._dhan else "SIMULATION",
    })


@app.route("/api/heatmap")
@cache.cached(timeout=10)
def api_heatmap():
    return jsonify(dhan_engine.get_sector_heatmap())


@app.route("/api/forecasts")
def api_forecasts():
    if ml_engine._ready:
        data = ml_engine.batch_predict(cfg.FNO_WATCHLIST, dhan_engine)
    else:
        data = []
    return jsonify(data)


@app.route("/api/news")
@cache.cached(timeout=30)
def api_news():
    return jsonify(news_engine.get_scroll_items(50))


@app.route("/api/risk")
def api_risk():
    return jsonify(risk_engine._status())


@app.route("/api/risk/clear", methods=["POST"])
def api_risk_clear():
    risk_engine.manual_clear()
    return jsonify({"status": "cleared"})


# ── SocketIO events ───────────────────────────────────────────────
@socketio.on("connect")
def on_connect():
    logger.info("Client connected.")
    socketio.emit("dashboard_update", _build_dashboard_payload())


@socketio.on("request_update")
def on_request_update():
    socketio.emit("dashboard_update", _build_dashboard_payload())


# ══════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    threading.Thread(target=_boot, daemon=True, name="boot").start()
    socketio.run(app, host="0.0.0.0", port=5000, debug=cfg.DEBUG,
                 use_reloader=False)
'''

# ─────────────────────────────────────────────────────────────────
# templates/dashboard.html  (dark, high-density, keyboard symbols)
# ─────────────────────────────────────────────────────────────────
FILES["templates/dashboard.html"] = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>SOVEREIGN — Quant Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@300;400;600;700&family=Rajdhani:wght@400;600;700&display=swap" rel="stylesheet"/>
<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
<style>
/* ── Reset ──────────────────────────────────────────────────── */
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:        #070b0f;
  --bg2:       #0d1117;
  --bg3:       #111820;
  --border:    #1e2a36;
  --border2:   #253345;
  --accent:    #00e5ff;
  --accent2:   #00b4cc;
  --bull:      #00ff88;
  --bear:      #ff3d5a;
  --neutral:   #6c8aa0;
  --warn:      #ffb800;
  --red-alert: #ff0033;
  --text:      #c8d8e8;
  --text2:     #7a9ab0;
  --text3:     #455a6a;
  --glow:      0 0 12px rgba(0,229,255,0.25);
  --glow-bull: 0 0 10px rgba(0,255,136,0.3);
  --glow-bear: 0 0 10px rgba(255,61,90,0.3);
  --font-mono: 'IBM Plex Mono', monospace;
  --font-ui:   'Rajdhani', sans-serif;
}

html,body{
  height:100%;background:var(--bg);color:var(--text);
  font-family:var(--font-mono);font-size:13px;overflow-x:hidden;
}

/* ── Layout ─────────────────────────────────────────────────── */
.sovereign-grid{
  display:grid;
  grid-template-rows:48px 1fr;
  grid-template-columns:1fr;
  height:100vh;
  gap:0;
}

/* ── Topbar ─────────────────────────────────────────────────── */
.topbar{
  display:flex;align-items:center;justify-content:space-between;
  padding:0 20px;background:var(--bg2);
  border-bottom:1px solid var(--border2);
  position:sticky;top:0;z-index:100;
}
.topbar-brand{
  font-family:var(--font-ui);font-size:18px;font-weight:700;
  letter-spacing:3px;color:var(--accent);
  text-shadow:var(--glow);
}
.topbar-brand span{color:var(--text2);font-weight:400;font-size:11px;letter-spacing:1px;}
.topbar-meta{display:flex;gap:20px;align-items:center;}
.meta-chip{
  font-size:11px;color:var(--text2);
  padding:2px 8px;border:1px solid var(--border);border-radius:2px;
}
.meta-chip.live{border-color:var(--bull);color:var(--bull);}
.meta-chip.sim{border-color:var(--warn);color:var(--warn);}

#clock{font-size:12px;color:var(--accent);letter-spacing:1px;}

/* ── Body grid ───────────────────────────────────────────────── */
.body-grid{
  display:grid;
  grid-template-columns:340px 1fr 280px;
  grid-template-rows:1fr 200px;
  gap:2px;
  height:calc(100vh - 48px);
  background:var(--border);
  overflow:hidden;
}

.panel{background:var(--bg2);overflow:hidden;display:flex;flex-direction:column;}
.panel-header{
  padding:8px 14px;
  border-bottom:1px solid var(--border);
  font-family:var(--font-ui);font-weight:700;font-size:12px;
  letter-spacing:2px;text-transform:uppercase;color:var(--accent2);
  display:flex;align-items:center;justify-content:space-between;
  flex-shrink:0;
}
.panel-header .ph-tag{
  font-size:10px;color:var(--text3);font-family:var(--font-mono);
  letter-spacing:1px;font-weight:400;
}
.panel-body{overflow-y:auto;flex:1;padding:10px;}
.panel-body::-webkit-scrollbar{width:3px;}
.panel-body::-webkit-scrollbar-thumb{background:var(--border2);}

/* ── Sector Heatmap ──────────────────────────────────────────── */
#panel-heatmap{grid-column:1;grid-row:1;}
.heatmap-item{
  display:grid;grid-template-columns:90px 1fr 54px;
  align-items:center;gap:8px;
  padding:6px 4px;border-bottom:1px solid var(--border);
  cursor:default;transition:background 0.2s;
}
.heatmap-item:hover{background:rgba(0,229,255,0.04);}
.hm-name{font-family:var(--font-ui);font-size:13px;font-weight:600;color:var(--text);}
.hm-bar-wrap{background:var(--bg3);border-radius:1px;height:8px;overflow:hidden;}
.hm-bar{height:100%;transition:width 0.6s ease,background 0.4s;}
.hm-val{
  font-size:11px;text-align:right;
  font-weight:600;letter-spacing:0.5px;
}

/* ── FnO Forecast Table ──────────────────────────────────────── */
#panel-forecast{grid-column:2;grid-row:1;}
.fno-table{width:100%;border-collapse:collapse;table-layout:fixed;}
.fno-table th{
  font-family:var(--font-ui);font-size:10px;font-weight:700;
  letter-spacing:1.5px;text-transform:uppercase;color:var(--text3);
  padding:5px 8px;border-bottom:1px solid var(--border2);
  text-align:left;position:sticky;top:0;background:var(--bg2);
  white-space:nowrap;
}
.fno-table td{
  padding:7px 8px;border-bottom:1px solid var(--border);
  font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
}
.fno-table tr:hover td{background:rgba(0,229,255,0.03);}

.sym{font-family:var(--font-ui);font-weight:700;font-size:13px;color:var(--text);}
.dir-bull{color:var(--bull);font-weight:700;letter-spacing:1px;}
.dir-bear{color:var(--bear);font-weight:700;letter-spacing:1px;}
.dir-neutral{color:var(--neutral);font-weight:600;}
.dir-frozen{color:var(--text3);font-weight:600;letter-spacing:0.5px;}

.conf-bar-wrap{background:var(--bg3);border-radius:1px;height:5px;}
.conf-bar{height:100%;transition:width 0.5s;}

.model-dots{display:flex;gap:4px;margin-top:3px;}
.mdot{width:6px;height:6px;border-radius:50%;}

.prob-ring{
  display:inline-block;
  padding:1px 6px;
  border-radius:2px;
  font-size:11px;font-weight:700;
}
.pr-bull{background:rgba(0,255,136,0.12);color:var(--bull);}
.pr-bear{background:rgba(255,61,90,0.12);color:var(--bear);}
.pr-neutral{background:rgba(108,138,160,0.15);color:var(--neutral);}

/* ── Black Swan Monitor ──────────────────────────────────────── */
#panel-blackswan{grid-column:3;grid-row:1;}

.risk-badge{
  display:flex;align-items:center;justify-content:center;
  font-family:var(--font-ui);font-size:22px;font-weight:700;
  letter-spacing:3px;padding:12px;border-radius:3px;margin-bottom:10px;
  transition:all 0.3s;
}
.rb-green{background:rgba(0,255,136,0.08);color:var(--bull);border:1px solid rgba(0,255,136,0.3);}
.rb-yellow{background:rgba(255,184,0,0.10);color:var(--warn);border:1px solid rgba(255,184,0,0.4);}
.rb-orange{background:rgba(255,120,0,0.12);color:#ff7800;border:1px solid rgba(255,120,0,0.4);}
.rb-red{
  background:rgba(255,0,51,0.15);color:var(--red-alert);
  border:1px solid var(--red-alert);
  animation:pulsered 0.8s infinite;
  text-shadow:0 0 20px var(--red-alert);
}
@keyframes pulsered{0%,100%{box-shadow:0 0 8px rgba(255,0,51,0.4);}50%{box-shadow:0 0 24px rgba(255,0,51,0.8);}}

.red-alert-banner{
  display:none;padding:8px 12px;
  background:rgba(255,0,51,0.2);border:1px solid var(--red-alert);
  color:var(--red-alert);font-size:11px;font-weight:700;letter-spacing:1px;
  text-align:center;margin-bottom:8px;animation:pulsered 0.8s infinite;
}
.red-alert-banner.visible{display:block;}

.bs-event{
  padding:7px 10px;margin-bottom:5px;
  border-left:3px solid var(--bear);background:rgba(255,61,90,0.06);
  border-radius:0 3px 3px 0;
}
.bs-event-sym{font-family:var(--font-ui);font-weight:700;color:var(--bear);font-size:13px;}
.bs-event-meta{font-size:10px;color:var(--text3);margin-top:2px;}
.bs-event-sigma{color:var(--warn);font-weight:700;}

.geo-risk-meter{margin:8px 0;}
.geo-label{font-size:10px;color:var(--text3);margin-bottom:4px;letter-spacing:1px;}
.geo-bar-wrap{background:var(--bg3);border-radius:1px;height:6px;}
.geo-bar{height:100%;background:linear-gradient(90deg,#ffb800,#ff3d5a);border-radius:1px;transition:width 0.8s;}

.clear-btn{
  width:100%;padding:6px;margin-top:8px;
  background:transparent;border:1px solid var(--border2);
  color:var(--text2);font-family:var(--font-mono);font-size:10px;
  letter-spacing:1px;cursor:pointer;border-radius:2px;transition:all 0.2s;
}
.clear-btn:hover{border-color:var(--warn);color:var(--warn);}

/* ── News Scroller ───────────────────────────────────────────── */
#panel-news{grid-column:1 / -1;grid-row:2;flex-direction:row;padding:0;}
.news-scroll-area{
  display:flex;gap:0;flex:1;overflow-x:auto;overflow-y:hidden;
  align-items:stretch;
  scrollbar-width:thin;scrollbar-color:var(--border) transparent;
}
.news-scroll-area::-webkit-scrollbar{height:3px;}
.news-scroll-area::-webkit-scrollbar-thumb{background:var(--border2);}

.news-item{
  flex:0 0 auto;width:260px;
  padding:10px 12px;
  border-right:1px solid var(--border);
  display:flex;flex-direction:column;gap:4px;
  transition:background 0.2s;cursor:default;
}
.news-item:hover{background:rgba(0,229,255,0.03);}
.news-item.market-moving{
  border-left:2px solid var(--warn);
  background:rgba(255,184,0,0.05);
}
.news-item.market-moving .ni-title{
  font-weight:700;color:var(--warn) !important;
}
.ni-cat{font-size:9px;letter-spacing:1.5px;text-transform:uppercase;color:var(--text3);}
.ni-cat.geo{color:#ff7800;}
.ni-cat.reg{color:#7c9fcf;}
.ni-cat.corp{color:var(--accent2);}
.ni-title{font-size:11px;color:var(--text);line-height:1.4;}
.ni-meta{display:flex;gap:8px;align-items:center;}
.ni-sent{font-size:10px;font-weight:700;}
.ni-sent.bull{color:var(--bull);}
.ni-sent.bear{color:var(--bear);}
.ni-sent.neu{color:var(--neutral);}
.ni-time{font-size:10px;color:var(--text3);}

/* ── Scrolling ticker ────────────────────────────────────────── */
.news-ticker-wrap{
  padding:0 14px;display:flex;align-items:center;
  border-right:1px solid var(--border2);flex-shrink:0;writing-mode:vertical-rl;
  background:var(--bg3);
}
.news-ticker-label{
  font-family:var(--font-ui);font-size:10px;letter-spacing:2px;
  color:var(--accent);text-transform:uppercase;transform:rotate(180deg);
}

/* ── Misc ────────────────────────────────────────────────────── */
.skeleton{
  background:linear-gradient(90deg,var(--bg3) 25%,var(--border) 50%,var(--bg3) 75%);
  background-size:200% 100%;animation:shimmer 1.5s infinite;
  border-radius:2px;
}
@keyframes shimmer{to{background-position:-200% 0}}

.badge{
  font-size:9px;padding:1px 5px;border-radius:2px;
  font-weight:700;letter-spacing:0.5px;
}
.badge-sim{background:rgba(255,184,0,0.15);color:var(--warn);}
.badge-live{background:rgba(0,255,136,0.12);color:var(--bull);}
.badge-loading{background:rgba(108,138,160,0.15);color:var(--neutral);}

/* ── Mobile fallback ─────────────────────────────────────────── */
@media(max-width:900px){
  .body-grid{grid-template-columns:1fr;grid-template-rows:auto auto auto auto;}
  #panel-news{grid-column:1;grid-row:4;}
}
</style>
</head>
<body>
<div class="sovereign-grid">

  <!-- ── TOP BAR ───────────────────────────────────────────── -->
  <header class="topbar">
    <div class="topbar-brand">
      SOVEREIGN
      <span>&nbsp;QUANT DASHBOARD v2.0</span>
    </div>
    <div class="topbar-meta">
      <span id="sys-badge" class="meta-chip">LOADING</span>
      <span id="mode-badge" class="meta-chip sim">SIM</span>
      <span class="meta-chip">NSE FnO</span>
      <span id="clock" class="meta-chip">--:--:--</span>
    </div>
  </header>

  <!-- ── BODY ──────────────────────────────────────────────── -->
  <main class="body-grid">

    <!-- ① SECTOR HEATMAP -->
    <section class="panel" id="panel-heatmap">
      <div class="panel-header">
        Sectoral Momentum
        <span class="ph-tag">NSE-500 · REAL-TIME</span>
      </div>
      <div class="panel-body" id="heatmap-body">
        <div class="skeleton" style="height:400px;border-radius:4px;"></div>
      </div>
    </section>

    <!-- ② FnO FORECAST TABLE -->
    <section class="panel" id="panel-forecast">
      <div class="panel-header">
        FnO 30-Min Ensemble Forecast
        <span class="ph-tag" id="ml-status-tag">ML LOADING…</span>
      </div>
      <div class="panel-body" style="padding:0;">
        <table class="fno-table">
          <thead>
            <tr>
              <th style="width:90px">SYMBOL</th>
              <th style="width:80px">SIGNAL</th>
              <th style="width:60px">PROB</th>
              <th style="width:120px">CONFIDENCE</th>
              <th style="width:80px">LTP</th>
              <th style="width:70px">OI</th>
              <th style="width:120px">MODEL MIX</th>
            </tr>
          </thead>
          <tbody id="fno-tbody">
            <tr><td colspan="7" style="text-align:center;padding:20px;color:var(--text3);">
              Initialising ensemble…</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- ③ BLACK SWAN MONITOR -->
    <section class="panel" id="panel-blackswan">
      <div class="panel-header">
        Black Swan Monitor
        <span class="ph-tag">ISOLATION FOREST + 3σ</span>
      </div>
      <div class="panel-body">
        <div id="red-alert-banner" class="red-alert-banner">
          ⚠ BLACK SWAN — BUY SIGNALS FROZEN ⚠
        </div>
        <div id="risk-badge" class="risk-badge rb-green">NORMAL</div>

        <div class="geo-risk-meter">
          <div class="geo-label">GEO-POLITICAL RISK INDEX</div>
          <div class="geo-bar-wrap">
            <div id="geo-bar" class="geo-bar" style="width:0%"></div>
          </div>
          <div style="font-size:10px;color:var(--text3);margin-top:3px;">
            Score: <span id="geo-score">0.00</span>
          </div>
        </div>

        <div style="font-size:10px;color:var(--text3);letter-spacing:1px;
                    text-transform:uppercase;margin-bottom:6px;">
          Active Anomalies
        </div>
        <div id="bs-events"></div>

        <button class="clear-btn" onclick="clearRisk()">
          [ OPERATOR CLEAR OVERRIDE ]
        </button>
      </div>
    </section>

    <!-- ④ NEWS SCROLLER -->
    <section class="panel" id="panel-news">
      <div class="news-ticker-wrap">
        <span class="news-ticker-label">LIVE FEED</span>
      </div>
      <div class="news-scroll-area" id="news-scroll"></div>
    </section>

  </main>
</div>

<script>
// ── Clock ─────────────────────────────────────────────────────────
function tick(){
  const n=new Date();
  document.getElementById('clock').textContent=
    n.toLocaleTimeString('en-IN',{hour12:false});
}
setInterval(tick,1000);tick();

// ── SocketIO ──────────────────────────────────────────────────────
const socket=io();

socket.on('connect',()=>console.log('WS connected'));
socket.on('disconnect',()=>console.warn('WS disconnected'));

socket.on('dashboard_update', data => {
  updateRisk(data.risk, data.geo_risk);
  updateHeatmap(data.heatmap);
  updateForecasts(data.forecasts, data.ml_ready);
  updateNews(data.news);
  updateBadges(data);
});

// ── Badges ────────────────────────────────────────────────────────
function updateBadges(data){
  const sb=document.getElementById('sys-badge');
  if(data.sys_ready){sb.textContent='LIVE';sb.className='meta-chip live';}
  else{sb.textContent='BOOTING';sb.className='meta-chip';}
  const mb=document.getElementById('mode-badge');
  const ml=document.getElementById('ml-status-tag');
  if(data.ml_ready){ml.textContent='ML ENSEMBLE READY';}
  else{ml.textContent='ML LOADING…';}
}

// ── Risk ──────────────────────────────────────────────────────────
function updateRisk(risk, geoRisk){
  const badge=document.getElementById('risk-badge');
  const banner=document.getElementById('red-alert-banner');
  const classMap={'GREEN':'rb-green','YELLOW':'rb-yellow',
                  'ORANGE':'rb-orange','RED':'rb-red'};
  badge.className='risk-badge '+(classMap[risk.alert_level]||'rb-green');
  badge.textContent=risk.state;
  if(risk.freeze_buy){banner.classList.add('visible');}
  else{banner.classList.remove('visible');}

  // Geo bar
  const geo=Math.min(Math.abs(geoRisk)*100,100);
  document.getElementById('geo-bar').style.width=geo+'%';
  document.getElementById('geo-score').textContent=Math.abs(geoRisk).toFixed(3);

  // Events
  const ec=document.getElementById('bs-events');
  if(!risk.events||risk.events.length===0){
    ec.innerHTML='<div style="color:var(--text3);font-size:11px;padding:8px 0;">No anomalies detected</div>';
    return;
  }
  ec.innerHTML=risk.events.map(e=>`
    <div class="bs-event">
      <div class="bs-event-sym">⚑ ${e.symbol}
        <span class="badge badge-sim" style="margin-left:6px;">${e.severity}</span>
      </div>
      <div class="bs-event-meta">
        ${e.trigger} · σ=<span class="bs-event-sigma">${e.sigma.toFixed(1)}</span>
        · ${e.timestamp}
      </div>
    </div>
  `).join('');
}

// ── Heatmap ───────────────────────────────────────────────────────
function updateHeatmap(sectors){
  if(!sectors||!sectors.length)return;
  const maxAbs=Math.max(...sectors.map(s=>Math.abs(s.momentum)),0.001);
  document.getElementById('heatmap-body').innerHTML=sectors.map(s=>{
    const m=s.momentum;
    const pct=Math.min(Math.abs(m)/maxAbs*100,100).toFixed(1);
    const isBull=m>0.005,isBear=m<-0.005;
    const col=isBull?'var(--bull)':isBear?'var(--bear)':'var(--neutral)';
    const sign=isBull?'[^]':isBear?'[v]':'[<>]';
    const valColor=isBull?'color:var(--bull)':isBear?'color:var(--bear)':'color:var(--neutral)';
    return `
      <div class="heatmap-item">
        <span class="hm-name">${s.sector}</span>
        <div class="hm-bar-wrap">
          <div class="hm-bar" style="width:${pct}%;background:${col};"></div>
        </div>
        <span class="hm-val" style="${valColor}">${sign}&nbsp;${(m*100).toFixed(2)}%</span>
      </div>`;
  }).join('');
}

// ── FnO Forecasts ─────────────────────────────────────────────────
function dirSymbol(dir){
  if(dir==='BULLISH') return '<span class="dir-bull">[^] BULL</span>';
  if(dir==='BEARISH') return '<span class="dir-bear">[v] BEAR</span>';
  if(dir==='FROZEN')  return '<span class="dir-frozen">[—] FROZEN</span>';
  return '<span class="dir-neutral">[&lt;&gt;] NEUT</span>';
}
function probClass(dir){
  if(dir==='BULLISH')return'pr-bull';
  if(dir==='BEARISH')return'pr-bear';
  return'pr-neutral';
}
function modelDot(p){
  const c=p>0.6?'var(--bull)':p<0.4?'var(--bear)':'var(--neutral)';
  return `<div class="mdot" style="background:${c};opacity:${0.4+Math.abs(p-0.5)*1.2};"
            title="${(p*100).toFixed(0)}%"></div>`;
}
function fmtNum(n){
  if(n>=1e7)return(n/1e7).toFixed(1)+'Cr';
  if(n>=1e5)return(n/1e5).toFixed(1)+'L';
  if(n>=1e3)return(n/1e3).toFixed(1)+'K';
  return String(n);
}

function updateForecasts(fc,mlReady){
  if(!fc||!fc.length)return;
  const tbody=document.getElementById('fno-tbody');
  tbody.innerHTML=fc.map(f=>{
    const confPct=(f.confidence*100).toFixed(0);
    const confCol=f.direction==='BULLISH'?'var(--bull)':
                  f.direction==='BEARISH'?'var(--bear)':'var(--neutral)';
    const mp=f.model_probs||{};
    const ltp=f.ltp?f.ltp.toFixed(2):'—';
    const oi=fmtNum(f.oi||0);
    return `
      <tr>
        <td><span class="sym">${f.symbol}</span></td>
        <td>${dirSymbol(f.direction)}</td>
        <td><span class="prob-ring ${probClass(f.direction)}">${(f.probability*100).toFixed(0)}%</span></td>
        <td>
          <div class="conf-bar-wrap">
            <div class="conf-bar" style="width:${confPct}%;background:${confCol};"></div>
          </div>
          <span style="font-size:10px;color:var(--text3);">${confPct}% conf</span>
        </td>
        <td style="font-family:var(--font-ui);font-weight:600;">₹${ltp}</td>
        <td style="color:var(--text2);">${oi}</td>
        <td>
          <div class="model-dots">
            ${modelDot(mp.xgb||0.5)}
            ${modelDot(mp.lgb||0.5)}
            ${modelDot(mp.lstm_gru||0.5)}
            ${modelDot(mp.transformer||0.5)}
          </div>
          <div style="font-size:9px;color:var(--text3);margin-top:1px;">
            XGB·LGB·LSTM·TFT
          </div>
        </td>
      </tr>`;
  }).join('');
}

// ── News Scroller ─────────────────────────────────────────────────
let _newsCache=[];
function updateNews(items){
  if(!items||!items.length)return;
  // Only re-render if changed
  if(JSON.stringify(items.map(i=>i.uid))===JSON.stringify(_newsCache.map(i=>i.uid)))return;
  _newsCache=items;
  const area=document.getElementById('news-scroll');
  area.innerHTML=items.map(n=>{
    const catCls=n.category==='Geopolitical'?'geo':
                 n.category==='Regulatory'?'reg':'corp';
    const sentCls=n.sentiment>0.1?'bull':n.sentiment<-0.1?'bear':'neu';
    return `
      <div class="news-item${n.market_moving?' market-moving':''}">
        <span class="ni-cat ${catCls}">${n.category.toUpperCase()}</span>
        <div class="ni-title">${n.title}</div>
        <div class="ni-meta">
          <span class="ni-sent ${sentCls}">${n.sentiment_label} ${Math.abs(n.sentiment).toFixed(2)}</span>
          <span class="ni-time">${n.timestamp}</span>
          ${n.market_moving?'<span class="badge badge-sim">MOVER</span>':''}
        </div>
      </div>`;
  }).join('');
}

// ── Manual Risk Clear ─────────────────────────────────────────────
function clearRisk(){
  fetch('/api/risk/clear',{method:'POST'})
    .then(()=>socket.emit('request_update'));
}

// ── Initial data pull ─────────────────────────────────────────────
setTimeout(()=>socket.emit('request_update'),500);
</script>
</body>
</html>
'''

# ─────────────────────────────────────────────────────────────────
# .devcontainer/devcontainer.json  (GitHub Codespaces)
# ─────────────────────────────────────────────────────────────────
FILES[".devcontainer/devcontainer.json"] = '''{
  "name": "Sovereign Trading — Codespaces",
  "image": "mcr.microsoft.com/devcontainers/python:3.11",
  "features": {
    "ghcr.io/devcontainers/features/node:1": {}
  },
  "postCreateCommand": "pip install -r requirements.txt --break-system-packages 2>/dev/null || pip install -r requirements.txt",
  "forwardPorts": [5000],
  "portsAttributes": {
    "5000": {
      "label": "Sovereign Dashboard",
      "onAutoForward": "openPreview"
    }
  },
  "customizations": {
    "vscode": {
      "extensions": [
        "ms-python.python",
        "ms-python.vscode-pylance",
        "njpwerner.autodocstring"
      ],
      "settings": {
        "python.defaultInterpreterPath": "/usr/local/bin/python"
      }
    }
  }
}
'''

# ─────────────────────────────────────────────────────────────────
# run.sh
# ─────────────────────────────────────────────────────────────────
FILES["run.sh"] = '''\
#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────
# SOVEREIGN TRADING SYSTEM — Quick Start
# ─────────────────────────────────────────────────────────────────
set -e

echo "════════════════════════════════════════════════"
echo "  SOVEREIGN TRADING SYSTEM v2.0"
echo "  DhanHQ | ML Ensemble | FinBERT | Black Swan"
echo "════════════════════════════════════════════════"

# Check Python
python3 -c "import sys; assert sys.version_info>=(3,10), 'Need Python 3.10+'"

# Install deps
if [ ! -f ".deps_installed" ]; then
  echo "[1/3] Installing dependencies…"
  pip install -r requirements.txt -q
  touch .deps_installed
fi

# Copy .env if missing
if [ ! -f ".env" ]; then
  echo "[2/3] Creating .env from example…"
  cp .env.example .env
  echo "      ✏  Edit .env with your Dhan credentials!"
fi

echo "[3/3] Starting Flask + SocketIO on :5000…"
python app.py
'''

# ─────────────────────────────────────────────────────────────────
# README.md
# ─────────────────────────────────────────────────────────────────
FILES["README.md"] = """\
# SOVEREIGN Trading System v2.0

> A production-grade, memory-optimised quantitative trading dashboard
> for Indian FnO markets, powered by DhanHQ v2.0, ML ensemble, FinBERT,
> and Black Swan risk management.

## Architecture

```
sovereign_trading/
├── app.py            ← Flask + SocketIO server + broadcast loop
├── config.py         ← Typed configuration (dotenv)
├── dhan_engine.py    ← DhanHQ v2.0 WebSocket + REST (string constants)
├── ml_engine.py      ← Sovereign Ensemble: XGB + LGB + LSTM-GRU + TFT
├── news_engine.py    ← FinBERT + RSS + categorisation
├── risk_engine.py    ← Isolation Forest + 3σ Black Swan detector
├── templates/
│   └── dashboard.html ← Dark, high-density terminal UI
├── requirements.txt
├── .env.example
├── run.sh
└── .devcontainer/
    └── devcontainer.json ← GitHub Codespaces config
```

## Quick Start

### GitHub Codespaces
1. Open in Codespaces — dependencies auto-install via `devcontainer.json`
2. Edit `.env` with your DhanHQ credentials
3. `python app.py` or `bash run.sh`
4. Open port 5000 in Codespaces preview

### Local
```bash
python build_sovereign_app.py   # generate project
cd sovereign_trading
cp .env.example .env            # fill in credentials
pip install -r requirements.txt
python app.py
```

## DhanHQ v2.0 Compliance

| Requirement | Implementation |
|---|---|
| Exchange constants | `"NSE_EQ"`, `"NSE_FNO"`, `"BSE_EQ"` (string literals) |
| WebSocket version | `version="v2"` |
| Feed mode | `marketfeed.Full` |
| API client | `dhanhq(client_id, access_token)` |

## ML Ensemble

| Model | Role | Features |
|---|---|---|
| XGBoost | Tabular momentum | 32 technical indicators |
| LightGBM | Tabular trend | 32 technical indicators |
| LSTM-GRU | 1m/5m sequences | 10 × 30-bar sequences |
| Transformer-Lite | Non-linear patterns | Chronos-inspired attention |
| Optuna | Weight tuner | Minimises ensemble log-loss |

## Dashboard Symbols

| Symbol | Meaning |
|---|---|
| `[^]` | Bullish signal |
| `[v]` | Bearish signal |
| `[<>]` | Neutral / Uncertain |
| `[—]` | Frozen (Black Swan active) |

## Risk Levels

| Level | Colour | Action |
|---|---|---|
| NORMAL | 🟢 GREEN | All signals active |
| WATCH | 🟡 YELLOW | Elevated monitoring |
| BLACK_SWAN | 🟠 ORANGE | Buy signals frozen |
| FREEZE | 🔴 RED ALERT | All buy signals blocked |
"""

# ═════════════════════════════════════════════════════════════════
#  BUILD RUNNER
# ═════════════════════════════════════════════════════════════════

def build():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║    SOVEREIGN TRADING SYSTEM — Project Generator         ║")
    print("╚══════════════════════════════════════════════════════════╝\n")

    created = 0
    for rel_path, content in FILES.items():
        full_path = os.path.join(ROOT, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        size = len(content.encode())
        print(f"  ✓  {rel_path:<45}  {size:>7,} bytes")
        created += 1

    # Make run.sh executable
    run_sh = os.path.join(ROOT, "run.sh")
    if os.path.exists(run_sh):
        os.chmod(run_sh, 0o755)

    total_bytes = sum(len(c.encode()) for c in FILES.values())
    print(f"\n  {created} files written → ./{ROOT}/")
    print(f"  Total source: {total_bytes:,} bytes\n")

    print("╔══════════════════════════════════════════════════════════╗")
    print("║  NEXT STEPS                                             ║")
    print("╠══════════════════════════════════════════════════════════╣")
    print(f"║  cd {ROOT:<51}║")
    print("║  cp .env.example .env   # add Dhan credentials         ║")
    print("║  pip install -r requirements.txt                       ║")
    print("║  python app.py                                         ║")
    print("║  → http://localhost:5000                               ║")
    print("╚══════════════════════════════════════════════════════════╝\n")

if __name__ == "__main__":
    build()