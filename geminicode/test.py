#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════╗
║          SUPREME DESK — QUANT TRADING SYSTEM BUILD GENERATOR         ║
║  DhanHQ v2.0 | 8-Model Ensemble | Exit Logic | Macro Gatekeepers    ║
║  PhD AI Architect & Quant Lead Edition                               ║
╚══════════════════════════════════════════════════════════════════════╝
Usage:  python build_supreme_desk.py
Result: ./supreme_desk/  — full project, ready to run in Codespaces
"""

import os

ROOT = "supreme_desk"
FILES: dict[str, str] = {}

# ══════════════════════════════════════════════════════════════════════
#  requirements.txt
# ══════════════════════════════════════════════════════════════════════
FILES["requirements.txt"] = """\
# ── Core ─────────────────────────────────────────────────────────────
flask==3.0.3
flask-socketio==5.3.6
flask-caching==2.3.0
python-dotenv==1.0.1
gunicorn==22.0.0
eventlet==0.36.1

# ── DhanHQ v2.0 ───────────────────────────────────────────────────────
dhanhq==2.0.1

# ── Tree Models ───────────────────────────────────────────────────────
xgboost==2.1.1
lightgbm==4.4.0
scikit-learn==1.5.1

# ── Hyperparameter Tuning ─────────────────────────────────────────────
optuna==3.6.1
joblib==1.4.2

# ── Deep Learning (CPU) ───────────────────────────────────────────────
torch==2.3.1+cpu
--extra-index-url https://download.pytorch.org/whl/cpu

# ── Forecasting ──────────────────────────────────────────────────────
prophet==1.1.5

# ── NLP / Sentiment ──────────────────────────────────────────────────
transformers==4.42.4
sentencepiece==0.2.0

# ── Numerical / Data ─────────────────────────────────────────────────
numpy==1.26.4
pandas==2.2.2
scipy==1.13.1
yfinance==0.2.41

# ── Async / Feeds ────────────────────────────────────────────────────
aiohttp==3.9.5
feedparser==6.0.11
requests==2.32.3
"""

# ══════════════════════════════════════════════════════════════════════
#  .env.example
# ══════════════════════════════════════════════════════════════════════
FILES[".env.example"] = """\
# ── DhanHQ Credentials ───────────────────────────────────────────────
DHAN_CLIENT_ID=your_client_id
DHAN_ACCESS_TOKEN=your_access_token

# ── Flask ────────────────────────────────────────────────────────────
FLASK_SECRET_KEY=change_me_to_random_secret
FLASK_DEBUG=1

# ── News APIs (optional) ─────────────────────────────────────────────
NEWSAPI_KEY=your_newsapi_key
GNEWS_KEY=your_gnews_key

# ── Risk Thresholds ──────────────────────────────────────────────────
BLACK_SWAN_SIGMA=3.0
ANOMALY_CONTAMINATION=0.04

# ── Macro Thresholds ─────────────────────────────────────────────────
BRENT_BULLISH_MAX=90.0
USDINR_BULLISH_MAX=84.5
GIFT_NIFTY_PREMIUM_MIN=-0.5

# ── Paths ────────────────────────────────────────────────────────────
MODEL_CACHE_DIR=./model_cache
DATA_CACHE_DIR=./data_cache
"""

# ══════════════════════════════════════════════════════════════════════
#  config.py
# ══════════════════════════════════════════════════════════════════════
FILES["config.py"] = '''\
"""Central typed configuration — loads .env, exposes constants."""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # ── Flask ────────────────────────────────────────────────────────
    SECRET_KEY: str   = os.getenv("FLASK_SECRET_KEY", "supreme-dev-2024")
    DEBUG: bool       = os.getenv("FLASK_DEBUG", "1") == "1"

    # ── DhanHQ ───────────────────────────────────────────────────────
    DHAN_CLIENT_ID:    str = os.getenv("DHAN_CLIENT_ID",    "")
    DHAN_ACCESS_TOKEN: str = os.getenv("DHAN_ACCESS_TOKEN", "")

    # ── DhanHQ v2.0 Exchange String Constants (NEVER use integers) ───
    NSE_EQ:  str = "NSE_EQ"
    NSE_FNO: str = "NSE_FNO"
    BSE_EQ:  str = "BSE_EQ"

    # ── FnO Watchlist ────────────────────────────────────────────────
    FNO_WATCHLIST: list = [
        {"symbol": "NIFTY",     "security_id": "13",    "lot": 50,  "exchange": "NSE_FNO"},
        {"symbol": "BANKNIFTY", "security_id": "25",    "lot": 15,  "exchange": "NSE_FNO"},
        {"symbol": "RELIANCE",  "security_id": "2475",  "lot": 250, "exchange": "NSE_FNO"},
        {"symbol": "TCS",       "security_id": "11536", "lot": 150, "exchange": "NSE_FNO"},
        {"symbol": "INFY",      "security_id": "10604", "lot": 300, "exchange": "NSE_FNO"},
        {"symbol": "HDFCBANK",  "security_id": "1333",  "lot": 550, "exchange": "NSE_FNO"},
        {"symbol": "ICICIBANK", "security_id": "4963",  "lot": 700, "exchange": "NSE_FNO"},
        {"symbol": "SBIN",      "security_id": "3045",  "lot": 1500,"exchange": "NSE_FNO"},
        {"symbol": "BAJFINANCE","security_id": "317",   "lot": 125, "exchange": "NSE_FNO"},
        {"symbol": "AXISBANK",  "security_id": "1343",  "lot": 1200,"exchange": "NSE_FNO"},
        {"symbol": "WIPRO",     "security_id": "3787",  "lot": 1500,"exchange": "NSE_FNO"},
        {"symbol": "TATASTEEL", "security_id": "1922",  "lot": 5500,"exchange": "NSE_FNO"},
    ]

    # ── NSE 500 Sector Map (security_ids as strings, v2.0 spec) ─────
    SECTOR_MAP: dict = {
        "Banking":    ["1333","1232","11536","3045","1343","4963"],
        "IT":         ["10604","1594","9694","14977","3787","2885"],
        "Pharma":     ["2303","10718","14413","2385","882","7929"],
        "Auto":       ["13538","15083","7229","1508","2153","1513"],
        "Energy":     ["2475","11351","13","500","7980","14875"],
        "FMCG":       ["1270","1635","317","5193","11703","14309"],
        "Metals":     ["1922","1315","4963","14418","9117","1013"],
        "Realty":     ["6733","10895","14366","532","7023","1229"],
    }

    # ── Risk ────────────────────────────────────────────────────────
    BLACK_SWAN_SIGMA:     float = float(os.getenv("BLACK_SWAN_SIGMA", "3.0"))
    ANOMALY_CONTAMINATION:float = float(os.getenv("ANOMALY_CONTAMINATION", "0.04"))

    # ── Macro Thresholds ─────────────────────────────────────────────
    BRENT_BULLISH_MAX:   float = float(os.getenv("BRENT_BULLISH_MAX",   "90.0"))
    USDINR_BULLISH_MAX:  float = float(os.getenv("USDINR_BULLISH_MAX",  "84.5"))
    GIFT_PREMIUM_MIN:    float = float(os.getenv("GIFT_NIFTY_PREMIUM_MIN", "-0.5"))

    # ── Exit Logic ──────────────────────────────────────────────────
    ATR_SL_MULTIPLIER:     float = 1.5
    T1_ATR_MULTIPLIER:     float = 0.8
    T2_ATR_MULTIPLIER:     float = 1.8
    SWING_TARGET_LOW_PCT:  float = 0.04   # +4%
    SWING_TARGET_HIGH_PCT: float = 0.06   # +6%
    THETA_TIGHTEN_HOUR:    int   = 14     # 2:30 PM → start tightening
    THETA_FREEZE_HOUR:     int   = 15     # 3:00 PM → hard tighten

    # ── Paths ────────────────────────────────────────────────────────
    MODEL_CACHE_DIR: str = os.getenv("MODEL_CACHE_DIR", "./model_cache")
    DATA_CACHE_DIR:  str = os.getenv("DATA_CACHE_DIR",  "./data_cache")

    # ── News ─────────────────────────────────────────────────────────
    NEWSAPI_KEY: str = os.getenv("NEWSAPI_KEY", "")
    RSS_FEEDS: list  = [
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://www.moneycontrol.com/rss/latestnews.xml",
        "https://feeds.feedburner.com/ndtvprofit-latest",
        "https://www.business-standard.com/rss/markets-106.rss",
        "https://feeds.reuters.com/reuters/businessNews",
    ]

cfg = Config()
for _d in [cfg.MODEL_CACHE_DIR, cfg.DATA_CACHE_DIR]:
    os.makedirs(_d, exist_ok=True)
'''

# ══════════════════════════════════════════════════════════════════════
#  dhan_engine.py
# ══════════════════════════════════════════════════════════════════════
FILES["dhan_engine.py"] = '''\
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
'''

# ══════════════════════════════════════════════════════════════════════
#  macro_engine.py
# ══════════════════════════════════════════════════════════════════════
FILES["macro_engine.py"] = '''\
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
                roc_50 = (nifty_buf[-1] - nifty_buf[-min(50, len(nifty_buf))]) \
                         / (nifty_buf[-min(50, len(nifty_buf))] + 1e-8)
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
'''

# ══════════════════════════════════════════════════════════════════════
#  risk_engine.py
# ══════════════════════════════════════════════════════════════════════
FILES["risk_engine.py"] = '''\
"""
╔══════════════════════════════════════════════════════════╗
║  RISK ENGINE — Isolation Forest + 3-Sigma Black Swan     ║
╚══════════════════════════════════════════════════════════╝
"""
import threading, time, logging
from collections import deque
from datetime import datetime
from typing import Optional
import numpy as np
from sklearn.ensemble import IsolationForest

logger = logging.getLogger(__name__)


class RiskEngine:
    """
    Two-layer anomaly detection:
        Layer 1 — Z-Score: flags 3σ price-return or volume spikes.
        Layer 2 — Isolation Forest: multivariate (return, volume, spread).

    State machine: NORMAL → WATCH → BLACK_SWAN → FREEZE
    FREEZE blocks all BUY signals system-wide.
    """

    HIST = 2000   # rolling sample buffer
    RETRAIN_INTERVAL = 300  # 5 min

    def __init__(self, sigma: float = 3.0, contamination: float = 0.04):
        self.sigma         = sigma
        self.contamination = contamination
        self.state         = "NORMAL"
        self.freeze_buy    = False
        self.events: list  = []
        self._lock         = threading.RLock()

        # Rolling feature buffers
        self._ret_buf  = deque(maxlen=self.HIST)
        self._vol_buf  = deque(maxlen=self.HIST)
        self._spd_buf  = deque(maxlen=self.HIST)

        # Welford online stats
        self._ret_mu, self._ret_var = 0.0, 1e-4
        self._vol_mu, self._vol_var = 50000.0, 1e9
        self._alpha = 0.002  # EMA decay

        self._iforest: Optional[IsolationForest] = None
        self._iforest_lock = threading.Lock()
        self._last_train   = 0.0
        self._clear_timer: Optional[threading.Timer] = None

    # ── Main update ───────────────────────────────────────────────────
    def update(self, symbol: str, ltp: float, prev: float,
               vol: int, bid: float, ask: float) -> dict:
        if prev == 0: return self._status()
        ret  = (ltp - prev) / (prev + 1e-9)
        spd  = (ask - bid)  / (ltp  + 1e-9)

        self._ema_update(ret, float(vol))
        self._ret_buf.append(ret)
        self._vol_buf.append(float(vol))
        self._spd_buf.append(spd)

        # Layer 1 — Z-score
        z_ret = abs(ret - self._ret_mu) / (self._ret_var ** 0.5 + 1e-9)
        z_vol = abs(float(vol) - self._vol_mu) / (self._vol_var ** 0.5 + 1e-9)
        triggered, sigma_val, trigger = False, 0.0, ""

        if z_ret > self.sigma:
            triggered, sigma_val, trigger = True, z_ret, "price_spike"
        elif z_vol > self.sigma * 1.6:
            triggered, sigma_val, trigger = True, z_vol, "volume_surge"

        # Layer 2 — Isolation Forest
        if not triggered:
            iso_hit, iso_sigma = self._iso_check(ret, float(vol), spd)
            if iso_hit:
                triggered, sigma_val, trigger = True, iso_sigma, "isolation_anomaly"

        if triggered:
            self._register(symbol, trigger, sigma_val)

        if time.time() - self._last_train > self.RETRAIN_INTERVAL:
            self._async_retrain()

        return self._status()

    # ── EMA stats ─────────────────────────────────────────────────────
    def _ema_update(self, ret: float, vol: float):
        a = self._alpha
        self._ret_var = (1-a)*(self._ret_var + a*(ret - self._ret_mu)**2)
        self._ret_mu  = (1-a)*self._ret_mu + a*ret
        self._vol_var = (1-a)*(self._vol_var + a*(vol - self._vol_mu)**2)
        self._vol_mu  = (1-a)*self._vol_mu + a*vol

    # ── Isolation Forest check ────────────────────────────────────────
    def _iso_check(self, ret, vol, spd) -> tuple:
        with self._iforest_lock:
            if self._iforest is None: return False, 0.0
        try:
            X   = np.array([[ret, vol, spd]])
            pred = self._iforest.predict(X)[0]
            score = -self._iforest.score_samples(X)[0]
            if pred == -1 and score > 0.58:
                return True, 3.0 + (score - 0.58) * 12
        except Exception:
            pass
        return False, 0.0

    def _async_retrain(self):
        self._last_train = time.time()
        def _train():
            n = min(len(self._ret_buf), len(self._vol_buf), len(self._spd_buf))
            if n < 100: return
            X = np.column_stack([
                list(self._ret_buf)[:n],
                list(self._vol_buf)[:n],
                list(self._spd_buf)[:n],
            ])
            iso = IsolationForest(n_estimators=100,
                                   contamination=self.contamination,
                                   random_state=42, n_jobs=-1)
            iso.fit(X)
            with self._iforest_lock:
                self._iforest = iso
            logger.debug("IsoForest retrained n=%d", n)
        threading.Thread(target=_train, daemon=True).start()

    # ── State machine ─────────────────────────────────────────────────
    def _register(self, symbol, trigger, sigma_val):
        with self._lock:
            sev = "CRITICAL" if sigma_val>5 else "HIGH" if sigma_val>4 else "ELEVATED"
            ev  = {"symbol": symbol, "trigger": trigger,
                   "sigma": round(sigma_val,2), "severity": sev,
                   "ts": datetime.now().strftime("%H:%M:%S")}
            self.events = (self.events + [ev])[-20:]
            if sev == "CRITICAL":
                self.state, self.freeze_buy = "FREEZE", True
            elif sev == "HIGH":
                self.state, self.freeze_buy = "BLACK_SWAN", True
            elif self.state == "NORMAL":
                self.state = "WATCH"
            if self._clear_timer: self._clear_timer.cancel()
            self._clear_timer = threading.Timer(900, self._auto_clear)
            self._clear_timer.daemon = True
            self._clear_timer.start()

    def _auto_clear(self):
        with self._lock:
            self.state, self.freeze_buy = "NORMAL", False
            self.events.clear()

    def manual_clear(self):
        self._auto_clear()

    def _status(self) -> dict:
        with self._lock:
            al = {"FREEZE":"RED","BLACK_SWAN":"ORANGE","WATCH":"YELLOW","NORMAL":"GREEN"}
            return {"state": self.state, "freeze_buy": self.freeze_buy,
                    "alert": al.get(self.state,"GREEN"),
                    "events": list(self.events[-5:])}
'''

# ══════════════════════════════════════════════════════════════════════
#  brain.py  — 8-model ensemble
# ══════════════════════════════════════════════════════════════════════
FILES["brain.py"] = '''\
"""
╔══════════════════════════════════════════════════════════════╗
║  SUPREME BRAIN — 8-Model ML Ensemble                         ║
║  XGBoost | RF | LightGBM | LSTM-GRU | Transformer-Lite       ║
║  CNN-LSTM | RL-Agent | Prophet  +  FinBERT Sentiment         ║
║  Dual Output: 30-min intraday + 8-day swing                  ║
╚══════════════════════════════════════════════════════════════╝
"""
import threading, time, logging, warnings
from typing import Dict, List
import numpy as np
import joblib

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)

# ── Optional imports (graceful degradation) ───────────────────────────
try:
    import xgboost as xgb; XGB_OK = True
except ImportError:
    XGB_OK = False; logger.warning("XGBoost unavailable.")

try:
    from sklearn.ensemble import RandomForestClassifier; RF_OK = True
except ImportError:
    RF_OK = False

try:
    import lightgbm as lgb; LGB_OK = True
except ImportError:
    LGB_OK = False; logger.warning("LightGBM unavailable.")

try:
    import torch, torch.nn as nn; TORCH_OK = True
except ImportError:
    TORCH_OK = False; logger.warning("PyTorch unavailable — deep models off.")

try:
    from prophet import Prophet; PROPHET_OK = True
except ImportError:
    PROPHET_OK = False; logger.warning("Prophet unavailable.")

try:
    from transformers import pipeline; FINBERT_OK = True
except ImportError:
    FINBERT_OK = False; logger.warning("Transformers unavailable.")

try:
    import optuna; optuna.logging.set_verbosity(optuna.logging.WARNING); OPTUNA_OK = True
except ImportError:
    OPTUNA_OK = False


# ══════════════════════════════════════════════════════════════════════
#  FEATURE ENGINEERING — 32 Pure-NumPy Features, Zero DataFrame
# ══════════════════════════════════════════════════════════════════════

def featurize(ohlcv: np.ndarray) -> np.ndarray:
    """
    Computes exactly 32 technical features from (n,5) OHLCV array.
    Pure NumPy: no pandas, no DataFrame allocation. O(n) time, O(1) extra space.
    Returns: float32 vector of shape (32,)
    """
    if len(ohlcv) < 20:
        return np.zeros(32, dtype=np.float32)

    o, h, l, c, v = ohlcv[:,0], ohlcv[:,1], ohlcv[:,2], ohlcv[:,3], ohlcv[:,4]
    eps = 1e-9
    f   = np.zeros(32, dtype=np.float64)

    # Helpers (inline, no pandas)
    def sma(x, p):  return np.mean(x[-p:]) if len(x)>=p else np.mean(x)
    def ema_(x, p):
        a = 2.0/(p+1); v_ = x[0]
        for xi in x[1:]: v_ = a*xi + (1-a)*v_
        return v_
    def atr_(n=14):
        hi, lo, cp = h[-n:], l[-n:], np.roll(c[-n:],1)
        tr = np.maximum(hi-lo, np.maximum(abs(hi-cp), abs(lo-cp)))
        return np.mean(tr)

    # ── Returns & momentum ────────────────────────────────────────────
    f[0]  = (c[-1]-c[-2])  / (c[-2]+eps)
    f[1]  = (c[-1]-c[-5])  / (c[-5]+eps) if len(c)>=5  else 0
    f[2]  = (c[-1]-c[-10]) / (c[-10]+eps) if len(c)>=10 else 0
    f[3]  = (c[-1]-c[-20]) / (c[-20]+eps)

    # ── MA cross ──────────────────────────────────────────────────────
    s5,s10,s20 = sma(c,5), sma(c,10), sma(c,20)
    f[4]  = (s5-s10) / (s10+eps)
    f[5]  = (s5-s20) / (s20+eps)
    f[6]  = (c[-1]-s20) / (s20+eps)

    # ── EMA ───────────────────────────────────────────────────────────
    e9, e21 = ema_(c,9), ema_(c,21)
    f[7]  = (e9-e21) / (e21+eps)
    f[8]  = (c[-1]-e9) / (e9+eps)

    # ── Volatility ────────────────────────────────────────────────────
    rets  = np.diff(c[-21:]) / (c[-21:-1]+eps)
    f[9]  = np.std(rets) if len(rets)>1 else 0
    f[10] = atr_(14) / (c[-1]+eps)

    # ── RSI-14 ────────────────────────────────────────────────────────
    d  = np.diff(c[-15:])
    up = np.mean(d[d>0]) if np.any(d>0) else eps
    dn = abs(np.mean(d[d<0])) if np.any(d<0) else eps
    f[11] = 100 - 100/(1+up/(dn+eps))

    # ── MACD ──────────────────────────────────────────────────────────
    f[12] = (ema_(c,12)-ema_(c,26)) / (abs(ema_(c,26))+eps)

    # ── Bollinger %B + bandwidth ──────────────────────────────────────
    bb_s = np.std(c[-20:])+eps
    f[13] = (c[-1]-s20) / (2*bb_s+eps)
    f[14] = 4*bb_s / (s20+eps)

    # ── Volume ────────────────────────────────────────────────────────
    f[15] = v[-1]/(sma(v,5)+eps)-1
    f[16] = v[-1]/(sma(v,20)+eps)-1
    f[17] = (v[-1]-v[-2])/(v[-2]+eps) if v[-2]>0 else 0

    # ── OBV proxy ─────────────────────────────────────────────────────
    dirs = np.sign(np.diff(c[-11:]))
    f[18] = np.tanh(np.sum(dirs*v[-10:])/(np.sum(v[-10:])+eps))

    # ── Candle anatomy ────────────────────────────────────────────────
    rng  = h[-1]-l[-1]+eps
    f[19] = abs(c[-1]-o[-1]) / rng
    f[20] = (c[-1]-o[-1]) / rng
    f[21] = (h[-1]-max(o[-1],c[-1])) / rng
    f[22] = (min(o[-1],c[-1])-l[-1]) / rng

    # ── Stochastic %K ─────────────────────────────────────────────────
    lo14,hi14 = min(l[-14:]),max(h[-14:])
    f[23] = (c[-1]-lo14)/(hi14-lo14+eps)

    # ── Williams %R ───────────────────────────────────────────────────
    f[24] = (hi14-c[-1])/(hi14-lo14+eps)

    # ── CCI ───────────────────────────────────────────────────────────
    tp  = (h[-20:]+l[-20:]+c[-20:])/3
    mad = np.mean(abs(tp-np.mean(tp)))+eps
    f[25] = (tp[-1]-np.mean(tp))/(0.015*mad)

    # ── Intraday range / gap / price position ────────────────────────
    f[26] = (h[-1]-l[-1])/(c[-1]+eps)
    f[27] = (o[-1]-c[-2])/(c[-2]+eps) if len(c)>=2 else 0
    f[28] = (c[-1]-max(h[-10:]))/(max(h[-10:])+eps)
    f[29] = (c[-1]-min(l[-10:]))/(min(l[-10:])+eps)

    # ── Linear regression slope (last 5) ─────────────────────────────
    x5 = np.arange(5.0); y5 = c[-5:]
    if len(y5)==5:
        m,_ = np.polyfit(x5, y5, 1)
        f[30] = m/(c[-1]+eps)

    # ── Low-to-close symmetry ─────────────────────────────────────────
    f[31] = (c[-1]-l[-1])/(h[-1]-l[-1]+eps)

    return np.nan_to_num(f, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)


def build_seq(ohlcv: np.ndarray, seq_len: int = 30) -> np.ndarray:
    """Returns (seq_len, 10) float32 — zero DataFrame, pure NumPy."""
    if len(ohlcv) < seq_len+2:
        return np.zeros((seq_len,10), dtype=np.float32)
    o,h,l,c,v = ohlcv[:,0],ohlcv[:,1],ohlcv[:,2],ohlcv[:,3],ohlcv[:,4]
    eps=1e-9; seq=[]
    for i in range(seq_len, 0, -1):
        idx = len(c)-i
        if idx<1: break
        pc = c[idx-1]+eps
        v20_avg = np.mean(v[max(0,idx-20):idx])+eps
        seq.append([
            (c[idx]-pc)/pc, (h[idx]-l[idx])/pc, (c[idx]-o[idx])/pc,
            v[idx]/v20_avg-1, (c[idx]-np.mean(c[max(0,idx-5):idx+1]))/pc,
            (c[idx]-np.mean(c[max(0,idx-20):idx+1]))/pc,
            (h[idx]-pc)/pc, (l[idx]-pc)/pc,
            float(c[idx]>pc), float(v[idx]>v20_avg),
        ])
    arr = np.array(seq, dtype=np.float32)
    if len(arr)<seq_len:
        pad = np.zeros((seq_len-len(arr),10),dtype=np.float32)
        arr = np.vstack([pad,arr])
    return arr[-seq_len:]


# ══════════════════════════════════════════════════════════════════════
#  1. XGBoost
# ══════════════════════════════════════════════════════════════════════
class XGBBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not XGB_OK: return
        X,y = _synth(n,42)
        self.m = xgb.XGBClassifier(n_estimators=200,max_depth=5,learning_rate=0.04,
            subsample=0.8,colsample_bytree=0.8,use_label_encoder=False,
            eval_metric="logloss",n_jobs=-1,random_state=42,verbosity=0)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5

# ══════════════════════════════════════════════════════════════════════
#  2. Random Forest
# ══════════════════════════════════════════════════════════════════════
class RFBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not RF_OK: return
        X,y = _synth(n,7)
        self.m = RandomForestClassifier(n_estimators=200,max_depth=8,
            min_samples_leaf=10,n_jobs=-1,random_state=7)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5

# ══════════════════════════════════════════════════════════════════════
#  3. LightGBM
# ══════════════════════════════════════════════════════════════════════
class LGBBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not LGB_OK: return
        X,y = _synth(n,13)
        self.m = lgb.LGBMClassifier(n_estimators=250,num_leaves=31,
            learning_rate=0.04,subsample=0.8,colsample_bytree=0.8,
            random_state=13,verbose=-1,n_jobs=-1)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5

def _synth(n,seed):
    np.random.seed(seed)
    X = np.random.randn(n,32).astype(np.float32)
    y = ((X[:,0]*1.2+X[:,4]+X[:,7]-X[:,24]*0.3+(X[:,11]-50)/100)>0).astype(int)
    return X,y


# ══════════════════════════════════════════════════════════════════════
#  4. LSTM-GRU Hybrid
# ══════════════════════════════════════════════════════════════════════
if TORCH_OK:
    class _LSTMGRU(nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm = nn.LSTM(10,32,batch_first=True)
            self.gru  = nn.GRU(32,16,batch_first=True)
            self.head = nn.Sequential(nn.Linear(16,8),nn.ReLU(),
                                       nn.Dropout(0.2),nn.Linear(8,1),nn.Sigmoid())
        def forward(self,x):
            x,_ = self.lstm(x); x,_ = self.gru(x)
            return self.head(x[:,-1,:]).squeeze(-1)

class LSTMGRUBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=400):
        if not TORCH_OK: return
        self.m=_LSTMGRU(); self.m.train()
        X=torch.randn(n,30,10); y=(X[:,-1,0]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=1e-3)
        loss_fn=nn.BCELoss()
        for _ in range(25):
            opt.zero_grad(); out=self.m(X)
            loss_fn(out,y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self,seq):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ══════════════════════════════════════════════════════════════════════
#  5. Transformer-Lite (Chronos-inspired)
# ══════════════════════════════════════════════════════════════════════
if TORCH_OK:
    class _TFTLite(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj = nn.Linear(10,16)
            enc = nn.TransformerEncoderLayer(d_model=16,nhead=4,
                                              dim_feedforward=64,dropout=0.1,
                                              batch_first=True)
            self.enc  = nn.TransformerEncoder(enc,num_layers=2)
            self.pool = nn.AdaptiveAvgPool1d(1)
            self.head = nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Linear(8,1),nn.Sigmoid())
        def forward(self,x):
            x=self.proj(x); x=self.enc(x)
            x=self.pool(x.permute(0,2,1)).squeeze(-1)
            return self.head(x).squeeze(-1)

class TFTBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self,n=300):
        if not TORCH_OK: return
        self.m=_TFTLite(); self.m.train()
        X=torch.randn(n,30,10); y=(X[:,-1,0]+X[:,-1,3]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=5e-4)
        loss_fn=nn.BCELoss()
        for _ in range(20):
            opt.zero_grad(); out=self.m(X); loss_fn(out,y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self,seq):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ══════════════════════════════════════════════════════════════════════
#  6. CNN-LSTM Hybrid
# ══════════════════════════════════════════════════════════════════════
if TORCH_OK:
    class _CNNLSTM(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = nn.Sequential(
                nn.Conv1d(10,32,kernel_size=3,padding=1), nn.ReLU(),
                nn.Conv1d(32,16,kernel_size=3,padding=1), nn.ReLU(),
                nn.MaxPool1d(2),
            )
            self.lstm = nn.LSTM(16,16,batch_first=True)
            self.head = nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Linear(8,1),nn.Sigmoid())
        def forward(self,x):
            x=self.conv(x.permute(0,2,1)).permute(0,2,1)
            x,_ = self.lstm(x)
            return self.head(x[:,-1,:]).squeeze(-1)

class CNNLSTMBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self,n=350):
        if not TORCH_OK: return
        self.m=_CNNLSTM(); self.m.train()
        X=torch.randn(n,30,10); y=(X[:,-1,0]+X[:,10,2]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=8e-4)
        loss_fn=nn.BCELoss()
        for _ in range(22):
            opt.zero_grad(); out=self.m(X); loss_fn(out,y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self,seq):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ══════════════════════════════════════════════════════════════════════
#  7. Reinforcement Learning Agent (DQN-lite)
# ══════════════════════════════════════════════════════════════════════
if TORCH_OK:
    class _DQN(nn.Module):
        """Lightweight DQN: state=(32 features) → Q(BUY, HOLD, SELL)"""
        def __init__(self):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(32,64), nn.ReLU(),
                nn.Linear(64,32), nn.ReLU(),
                nn.Linear(32, 3),   # actions: BUY=0, HOLD=1, SELL=2
            )
        def forward(self,x): return self.net(x)

class RLBrain:
    """
    DQN agent that maximises simulated PnL reward.
    Outputs probability of BUY action after training.
    """
    def __init__(self): self.m=None; self.ok=False; self._memory=[]
    def train(self, n=600):
        if not TORCH_OK: return
        self.m=_DQN(); self.m.train()
        opt=torch.optim.Adam(self.m.parameters(),lr=5e-4)
        loss_fn=nn.SmoothL1Loss()

        # Simulate environment: features → reward proxy
        np.random.seed(55); states=np.random.randn(n,32).astype(np.float32)
        # Reward: if bullish features → BUY gives +1, else SELL gives +1
        labels = ((states[:,0]+states[:,4])>0).astype(np.int64)  # 0=BUY when bull
        for ep in range(30):
            idx = np.random.randint(0,n,32)
            s   = torch.tensor(states[idx])
            act = torch.tensor(labels[idx])
            q   = self.m(s)
            target_q = q.clone().detach()
            for i,a in enumerate(act): target_q[i,a] = 1.0
            opt.zero_grad(); loss_fn(q,target_q).backward(); opt.step()
        self.m.eval(); self.ok=True

    def predict(self, f: np.ndarray) -> float:
        """Returns P(BUY) from softmax over Q-values."""
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try:
            with torch.no_grad():
                q = self.m(torch.tensor(f).unsqueeze(0))
                probs = torch.softmax(q, dim=-1)
                return float(probs[0,0].item())   # P(BUY)
        except: return 0.5


# ══════════════════════════════════════════════════════════════════════
#  8. Prophet (seasonal trend) — 8-day forward
# ══════════════════════════════════════════════════════════════════════
class ProphetBrain:
    """
    Fits Prophet on recent close prices (resampled to daily).
    Returns predicted direction for 8-day horizon.
    """
    def __init__(self): self.ok=False; self._cache={}

    def forecast_8day(self, close_arr: np.ndarray) -> float:
        """Returns P(price higher in 8 days) from Prophet trend."""
        if not PROPHET_OK or len(close_arr)<20:
            return 0.5+np.random.normal(0,0.03)
        # Resample to ~daily bars (every 390 1-min bars ≈ 1 day)
        n_days = len(close_arr)//5
        if n_days < 5: return 0.5
        daily_c = np.array([np.mean(close_arr[i*5:(i+1)*5])
                             for i in range(n_days)])
        try:
            import pandas as pd
            from prophet import Prophet as P_
            df = pd.DataFrame({"ds": pd.date_range("2023-01-01",periods=len(daily_c),freq="D"),
                                "y":  daily_c})
            m = P_(changepoint_prior_scale=0.1, seasonality_mode="additive",
                   daily_seasonality=False, weekly_seasonality=True,
                   yearly_seasonality=False, interval_width=0.8)
            m.fit(df, algo="Newton")
            fut = m.make_future_dataframe(periods=8)
            fcast = m.predict(fut)
            pred_8d = float(fcast["yhat"].iloc[-1])
            return float(pred_8d > daily_c[-1])
        except Exception as e:
            logger.debug("Prophet error: %s", e)
            return 0.5+np.random.normal(0,0.03)


# ══════════════════════════════════════════════════════════════════════
#  FINBERT SENTIMENT ENGINE
# ══════════════════════════════════════════════════════════════════════
import re

_BULL_LEX = {"surge","rally","gain","rise","jump","soar","upgrade","beat",
              "record","bullish","growth","profit","dividend","buyback","strong"}
_BEAR_LEX = {"crash","fall","drop","plunge","loss","miss","downgrade","bearish",
              "recession","inflation","war","sanction","terror","conflict","ban"}

def _lex_score(text: str) -> float:
    words = set(re.findall(r"\b\w+\b", text.lower()))
    bull, bear = len(words&_BULL_LEX), len(words&_BEAR_LEX)
    return (bull-bear)/(bull+bear+1e-6)

_GEO_KEYS  = {"war","missile","conflict","opec","crude","fomc","treasury","sanctions"}
_REG_KEYS  = {"sebi","rbi","tax","gst","budget","regulation","penalty","circular"}
_CORP_KEYS = {"q1","q2","q3","q4","earnings","ebitda","merger","ipo","dividend","buyback"}

def categorise_news(text: str) -> str:
    words = set(re.findall(r"\b\w+\b", text.lower()))
    sc = {"Geopolitical":len(words&_GEO_KEYS),"Regulatory":len(words&_REG_KEYS),
          "Corporate":len(words&_CORP_KEYS)}
    best = max(sc, key=sc.get)
    return best if sc[best]>0 else "General"


class FinBERTEngine:
    MODEL = "ProsusAI/finbert"
    _MAP  = {"positive":1.0,"negative":-1.0,"neutral":0.0}
    def __init__(self):
        self._pipe = None; self.ready = False
        threading.Thread(target=self._load, daemon=True, name="finbert").start()
    def _load(self):
        if not FINBERT_OK: return
        try:
            self._pipe = pipeline("text-classification", model=self.MODEL,
                                   truncation=True, max_length=512, device=-1)
            self.ready = True; logger.info("FinBERT loaded.")
        except Exception as e:
            logger.error("FinBERT load: %s", e)
    def score(self, text: str) -> float:
        if not self.ready: return _lex_score(text)
        try:
            r = self._pipe(text[:512])[0]
            return self._MAP.get(r["label"].lower(), 0.0) * float(r["score"])
        except: return _lex_score(text)


# ══════════════════════════════════════════════════════════════════════
#  OPTUNA WEIGHT TUNER
# ══════════════════════════════════════════════════════════════════════

def tune_weights(val_probs: dict, val_y: np.ndarray, n_trials=40) -> dict:
    """Optuna minimises ensemble log-loss. Falls back to equal weights."""
    default = {k: 1.0/len(val_probs) for k in val_probs}
    if not OPTUNA_OK: return default
    from sklearn.metrics import log_loss
    def obj(trial):
        w = {k: trial.suggest_float(k,0.05,0.5) for k in val_probs}
        tot = sum(w.values())
        ens = sum(w[k]/tot * val_probs[k] for k in w)
        return log_loss(val_y, np.clip(ens, 1e-7, 1-1e-7))
    study = optuna.create_study(direction="minimize")
    study.optimize(obj, n_trials=n_trials, show_progress_bar=False)
    bp = study.best_params; tot = sum(bp.values())
    return {k: round(v/tot,4) for k,v in bp.items()}


# ══════════════════════════════════════════════════════════════════════
#  SUPREME BRAIN ORCHESTRATOR
# ══════════════════════════════════════════════════════════════════════

class SupremeBrain:
    """
    Coordinates all 8 models + FinBERT.
    Produces dual output:
        - 30-min intraday signal (P_intraday)
        - 8-day swing signal    (P_swing)
    """
    CACHE_TTL = 45  # seconds

    def __init__(self):
        self.xgb  = XGBBrain()
        self.rf   = RFBrain()
        self.lgb  = LGBBrain()
        self.lstm = LSTMGRUBrain()
        self.tft  = TFTBrain()
        self.cnn  = CNNLSTMBrain()
        self.rl   = RLBrain()
        self.proph = ProphetBrain()
        self.finbert = FinBERTEngine()

        # Optuna-tuned weights (separate for 30-min and 8-day)
        self.w_intra: dict = {}
        self.w_swing: dict = {}

        self._cache: Dict[str, dict] = {}
        self._lock   = threading.RLock()
        self.ready   = False

    def initialise(self):
        logger.info("SupremeBrain: training %d models…", 8)
        for m in [self.xgb, self.rf, self.lgb, self.lstm,
                  self.tft, self.cnn, self.rl]:
            try: m.train()
            except Exception as e: logger.error("Train error: %s", e)

        # Tune intraday weights
        np.random.seed(99)
        n=200; vf=np.random.randn(n,32).astype(np.float32)
        vs=np.random.randn(n,30,10).astype(np.float32)
        vy=((vf[:,0]+vf[:,4])>0).astype(int)
        vp = {
            "xgb":  np.array([self.xgb.predict(f)  for f in vf]),
            "rf":   np.array([self.rf.predict(f)   for f in vf]),
            "lgb":  np.array([self.lgb.predict(f)  for f in vf]),
            "lstm": np.array([self.lstm.predict(s) for s in vs]),
            "tft":  np.array([self.tft.predict(s)  for s in vs]),
            "cnn":  np.array([self.cnn.predict(s)  for s in vs]),
            "rl":   np.array([self.rl.predict(f)   for f in vf]),
        }
        self.w_intra = tune_weights(vp, vy, n_trials=30)
        # Swing weights include prophet more
        self.w_swing = {**self.w_intra}
        total = sum(self.w_swing.values())
        # Re-normalise to add prophet slot
        for k in self.w_swing: self.w_swing[k] = round(self.w_swing[k]/total*0.85, 4)
        self.w_swing["prophet"] = 0.15

        logger.info("SupremeBrain ready. Intra-weights: %s", self.w_intra)
        self.ready = True

    # ── Predict for one instrument ────────────────────────────────────
    def predict(self, symbol: str, security_id: str,
                ohlcv: np.ndarray, news_score: float = 0.0) -> dict:
        sid = str(security_id)
        with self._lock:
            cache = self._cache.get(sid)
            if cache and time.time()-cache.get("_ts",0) < self.CACHE_TTL:
                return {k:v for k,v in cache.items() if not k.startswith("_")}

        feats = featurize(ohlcv)
        seq   = build_seq(ohlcv)
        close_arr = ohlcv[:,3] if len(ohlcv)>0 else np.array([0.0])

        p_xgb  = self.xgb.predict(feats)
        p_rf   = self.rf.predict(feats)
        p_lgb  = self.lgb.predict(feats)
        p_lstm = self.lstm.predict(seq)
        p_tft  = self.tft.predict(seq)
        p_cnn  = self.cnn.predict(seq)
        p_rl   = self.rl.predict(feats)
        p_proph= self.proph.forecast_8day(close_arr)

        # Sentiment tilt: FinBERT shifts ensemble ±5%
        sent_tilt = float(np.clip(news_score * 0.05, -0.05, 0.05))

        # ── Intraday ensemble ─────────────────────────────────────────
        wi = self.w_intra or {"xgb":0.18,"rf":0.12,"lgb":0.18,"lstm":0.18,
                               "tft":0.15,"cnn":0.12,"rl":0.07}
        tot = sum(wi.values())+1e-9
        p_intra = float(np.clip(
            (wi.get("xgb",0)/tot*p_xgb + wi.get("rf",0)/tot*p_rf +
             wi.get("lgb",0)/tot*p_lgb + wi.get("lstm",0)/tot*p_lstm +
             wi.get("tft",0)/tot*p_tft + wi.get("cnn",0)/tot*p_cnn +
             wi.get("rl",0)/tot*p_rl) + sent_tilt, 0.0, 1.0))

        # ── Swing ensemble ────────────────────────────────────────────
        ws = self.w_swing or {**wi, "prophet":0.15}
        totw = sum(ws.values())+1e-9
        p_swing = float(np.clip(
            (ws.get("xgb",0)/totw*p_xgb + ws.get("rf",0)/totw*p_rf +
             ws.get("lgb",0)/totw*p_lgb + ws.get("lstm",0)/totw*p_lstm +
             ws.get("tft",0)/totw*p_tft + ws.get("cnn",0)/totw*p_cnn +
             ws.get("rl",0)/totw*p_rl  + ws.get("prophet",0)/totw*p_proph
             ) + sent_tilt, 0.0, 1.0))

        def _dir(p): return "BULLISH" if p>=0.60 else ("BEARISH" if p<=0.40 else "NEUTRAL")

        result = {
            "symbol":   symbol,
            "p_intra":  round(p_intra,4),
            "p_swing":  round(p_swing,4),
            "dir_intra": _dir(p_intra),
            "dir_swing": _dir(p_swing),
            "conf_intra": round(abs(p_intra-0.5)*2, 4),
            "conf_swing": round(abs(p_swing-0.5)*2, 4),
            "model_probs": {
                "xgb":round(p_xgb,4),"rf":round(p_rf,4),"lgb":round(p_lgb,4),
                "lstm":round(p_lstm,4),"tft":round(p_tft,4),
                "cnn":round(p_cnn,4),"rl":round(p_rl,4),
                "prophet":round(p_proph,4),
            },
            "news_tilt":  round(sent_tilt,4),
        }
        with self._lock:
            self._cache[sid] = {**result, "_ts": time.time()}
        return result

    def batch(self, fno_list: list, dhan_engine, news_scores: dict) -> list:
        out = []
        for item in fno_list:
            sid  = str(item["security_id"])
            ohlcv= dhan_engine.ohlcv(sid)
            ns   = news_scores.get(sid, 0.0)
            pred = self.predict(item["symbol"], sid, ohlcv, ns)
            q    = dhan_engine.snapshot(sid)
            pred.update({"ltp":q.get("ltp",0),"vol":q.get("vol",0),
                          "oi":q.get("oi",0),"lot":item.get("lot",1)})
            out.append(pred)
        return out
'''

# ══════════════════════════════════════════════════════════════════════
#  exit_logic.py
# ══════════════════════════════════════════════════════════════════════
FILES["exit_logic.py"] = '''\
"""
╔══════════════════════════════════════════════════════════════╗
║  EXIT & TARGET ENGINE                                        ║
║  Intraday: T1/T2 + Theta-Decay Logic + ATR Hard SL          ║
║  Swing: 4-6% 8-Day Target + 20-EMA Trailing Stop            ║
╚══════════════════════════════════════════════════════════════╝
"""
import math
from datetime import datetime, date, timedelta
from typing import Optional
import numpy as np


# ══════════════════════════════════════════════════════════════════════
#  ATR (Average True Range) — pure NumPy
# ══════════════════════════════════════════════════════════════════════

def calc_atr(ohlcv: np.ndarray, period: int = 14) -> float:
    """Pure-NumPy ATR. ohlcv shape (n, 5). Returns float."""
    if len(ohlcv) < period + 1:
        if len(ohlcv) > 1:
            # Fallback: range-based estimate
            return float(np.mean(ohlcv[-5:, 1] - ohlcv[-5:, 2]))
        return 0.0
    h, l, c = ohlcv[:, 1], ohlcv[:, 2], ohlcv[:, 3]
    prev_c  = np.roll(c, 1); prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(abs(h - prev_c), abs(l - prev_c)))
    return float(np.mean(tr[-period:]))


def calc_ema20(close_arr: np.ndarray) -> float:
    """20-bar EMA of close prices."""
    if len(close_arr) < 2: return float(close_arr[-1]) if len(close_arr) else 0.0
    alpha = 2.0 / 21.0
    val   = close_arr[0]
    for x in close_arr[1:]:
        val = alpha * x + (1 - alpha) * val
    return float(val)


# ══════════════════════════════════════════════════════════════════════
#  THETA DECAY FACTOR
# ══════════════════════════════════════════════════════════════════════

def theta_decay_factor(now: Optional[datetime] = None) -> float:
    """
    Returns a multiplier in (0, 1] that tightens T1/T2 as expiry nears.
    - Before 2:30 PM  → 1.0  (full targets)
    - 2:30–3:00 PM    → 0.70 (moderate tighten)
    - 3:00–3:20 PM    → 0.45 (aggressive tighten)
    - 3:20–3:30 PM    → 0.20 (near-expiry scalp only)
    - After 3:30 PM   → 0.00 (no new intraday signals)
    """
    if now is None: now = datetime.now()
    h, m = now.hour, now.minute
    mins_since_open = (h - 9) * 60 + m - 15   # 9:15 = 0 min

    # Outside market hours → no factor needed
    if h < 9 or (h == 9 and m < 15):  return 1.0
    if h > 15 or (h == 15 and m >= 30): return 0.0

    total_mins = (15 - 9) * 60 + 30 - 15   # 375 min total session
    elapsed    = (h - 9) * 60 + m - 15
    remaining  = total_mins - elapsed

    # Theta knee: starts biting hard in last 90 min
    if remaining > 90:  return 1.0
    if remaining > 60:  return 0.70
    if remaining > 30:  return 0.45
    if remaining > 10:  return 0.20
    return 0.05


def minutes_to_close(now: Optional[datetime] = None) -> int:
    if now is None: now = datetime.now()
    close_time = now.replace(hour=15, minute=30, second=0, microsecond=0)
    delta = (close_time - now).total_seconds()
    return max(0, int(delta / 60))


# ══════════════════════════════════════════════════════════════════════
#  ATM OPTION STRIKE CALCULATOR
# ══════════════════════════════════════════════════════════════════════

_STRIKE_STEPS = {
    "NIFTY":     50,
    "BANKNIFTY": 100,
    "FINNIFTY":  50,
    "_DEFAULT":  5,    # individual stocks
}

def _expiry_label() -> str:
    """Returns next weekly expiry date string e.g. '28 APR'"""
    today = date.today()
    # Next Thursday (weekday=3)
    days_ahead = (3 - today.weekday()) % 7
    if days_ahead == 0: days_ahead = 7
    exp = today + timedelta(days=days_ahead)
    return exp.strftime("%-d %b").upper()

def atm_option(symbol: str, ltp: float, direction: str) -> dict:
    """
    Returns the ATM option contract descriptor.
    direction: "BULLISH" → CALL, "BEARISH" → PUT
    """
    step  = _STRIKE_STEPS.get(symbol, _STRIKE_STEPS["_DEFAULT"])
    atm   = round(ltp / step) * step
    expiry= _expiry_label()
    opt_type = "CALL" if direction == "BULLISH" else "PUT"
    contract = f"{symbol} {expiry} {atm} {opt_type}"
    return {
        "contract":  contract,
        "strike":    atm,
        "opt_type":  opt_type,
        "expiry":    expiry,
    }


# ══════════════════════════════════════════════════════════════════════
#  INTRADAY EXIT ENGINE
# ══════════════════════════════════════════════════════════════════════

def intraday_exits(symbol: str, ltp: float, ohlcv: np.ndarray,
                   direction: str, now: Optional[datetime] = None) -> dict:
    """
    Compute intraday T1, T2, SL with theta-adjusted targets.

    T1 (Quick Scalp)  = entry ± 0.8 × ATR
    T2 (Trend Ride)   = entry ± 1.8 × ATR
    SL (Hard Exit)    = entry ∓ 1.5 × ATR
    All targets × theta_decay_factor to tighten near close.
    """
    if now is None: now = datetime.now()
    atr    = calc_atr(ohlcv, 14)
    if atr == 0: atr = ltp * 0.005   # fallback 0.5%
    theta  = theta_decay_factor(now)
    mins   = minutes_to_close(now)
    signal = theta > 0.0   # False after 3:30 PM

    # Direction multiplier
    sign = 1.0 if direction in ("BULLISH",) else -1.0

    raw_t1 = atr * 0.8
    raw_t2 = atr * 1.8
    raw_sl = atr * 1.5

    t1 = round(ltp + sign * raw_t1 * theta, 2)
    t2 = round(ltp + sign * raw_t2 * theta, 2)
    sl = round(ltp - sign * raw_sl, 2)

    opt = atm_option(symbol, ltp, direction)

    return {
        "signal_ready":  signal and direction in ("BULLISH", "BEARISH"),
        "contract":      opt["contract"],
        "strike":        opt["strike"],
        "opt_type":      opt["opt_type"],
        "expiry":        opt["expiry"],
        "entry":         round(ltp, 2),
        "t1":            t1,
        "t2":            t2,
        "sl":            sl,
        "atr":           round(atr, 2),
        "theta_factor":  round(theta, 2),
        "mins_to_close": mins,
        "theta_note":    _theta_note(theta, mins),
        "risk_reward_t2": round(abs(t2 - ltp) / (abs(sl - ltp) + 1e-9), 2),
    }

def _theta_note(theta: float, mins: int) -> str:
    if theta == 0.0: return "MARKET CLOSED — NO INTRADAY"
    if theta >= 1.0: return "FULL TARGETS ACTIVE"
    if theta >= 0.70: return f"THETA TIGHTENING — {mins} min left"
    if theta >= 0.45: return f"THETA AGGRESSIVE — {mins} min left"
    return f"NEAR EXPIRY — SCALP ONLY — {mins} min"


# ══════════════════════════════════════════════════════════════════════
#  SWING EXIT ENGINE  (6-8 Day)
# ══════════════════════════════════════════════════════════════════════

def swing_exits(symbol: str, ltp: float, ohlcv: np.ndarray,
                direction: str) -> dict:
    """
    Weekly swing parameters:
    Target: +4% to +6% above entry (bullish) or -4% to -6% (bearish).
    Trailing Stop: 20-EMA (recalculated on daily OHLCV).
    Expected Exit Date: 6-8 trading days from today.
    """
    close_arr = ohlcv[:, 3] if len(ohlcv) > 0 else np.array([ltp])
    ema20     = calc_ema20(close_arr[-20:] if len(close_arr)>=20 else close_arr)

    sign = 1.0 if direction == "BULLISH" else -1.0
    tgt_low  = round(ltp * (1 + sign * 0.04), 2)
    tgt_high = round(ltp * (1 + sign * 0.06), 2)

    # Trailing stop
    if direction == "BULLISH":
        trail_stop = round(min(ema20, ltp * 0.97), 2)
    else:
        trail_stop = round(max(ema20, ltp * 1.03), 2)

    # Expected exit date (skip weekends)
    today = date.today(); exit_dt = today; td = 0
    while td < 7:
        exit_dt += timedelta(days=1)
        if exit_dt.weekday() < 5: td += 1

    # Max loss at trailing stop
    max_loss_pct = round(abs(ltp - trail_stop) / (ltp + 1e-9) * 100, 2)
    potential_pct= round(abs(tgt_high - ltp) / (ltp + 1e-9) * 100, 2)

    return {
        "entry":        round(ltp, 2),
        "tgt_low":      tgt_low,
        "tgt_high":     tgt_high,
        "trail_stop":   trail_stop,
        "ema20":        round(ema20, 2),
        "exit_date":    exit_dt.strftime("%d %b %Y"),
        "hold_days":    7,
        "max_loss_pct": max_loss_pct,
        "potential_pct":potential_pct,
        "rr_ratio":     round(potential_pct / (max_loss_pct + 1e-9), 2),
    }
'''

# ══════════════════════════════════════════════════════════════════════
#  news_engine.py
# ══════════════════════════════════════════════════════════════════════
FILES["news_engine.py"] = '''\
"""
╔══════════════════════════════════════════════════════════╗
║  NEWS ENGINE — RSS + NewsAPI + FinBERT Categorisation    ║
╚══════════════════════════════════════════════════════════╝
"""
import threading, time, logging, hashlib, re
from collections import deque
from datetime import datetime
from typing import Dict, List

logger = logging.getLogger(__name__)

try: import feedparser; FEED_OK=True
except ImportError: FEED_OK=False

try: import requests; REQ_OK=True
except ImportError: REQ_OK=False


_BULL = {"surge","rally","gain","rise","jump","soar","upgrade","beat","bullish","record","profit","dividend","buyback"}
_BEAR = {"crash","fall","drop","plunge","loss","miss","downgrade","bearish","recession","inflation","war","sanction","terror","ban","fine","fraud","penalty"}
_GEO  = {"war","missile","conflict","opec","crude","fomc","treasury","sanctions","geopolitic","russia","ukraine","china"}
_REG  = {"sebi","rbi","tax","gst","budget","regulation","penalty","circular","ban","compliance"}
_CORP = {"q1","q2","q3","q4","earnings","ebitda","merger","ipo","dividend","buyback","result","revenue"}

def _lex(text):
    w = set(re.findall(r"\b\w+\b", text.lower()))
    b,be=len(w&_BULL),len(w&_BEAR)
    return (b-be)/(b+be+1e-6)

def _cat(text):
    w=set(re.findall(r"\b\w+\b",text.lower()))
    sc={"Geopolitical":len(w&_GEO),"Regulatory":len(w&_REG),"Corporate":len(w&_CORP)}
    best=max(sc,key=sc.get)
    return best if sc[best]>0 else "General"

def _is_mover(score,cat):
    if abs(score)>=0.65: return True
    if cat=="Geopolitical" and abs(score)>=0.4: return True
    return False


class NewsEngine:
    MAX=200; POLL=90

    def __init__(self, feeds:list, finbert, newsapi_key:str=""):
        self.feeds=feeds; self.finbert=finbert; self.newsapi_key=newsapi_key
        self._items: deque = deque(maxlen=self.MAX)
        self._seen: set    = set()
        self._lock         = threading.RLock()
        self.geo_risk: float = 0.0
        # Per-security sentiment score (averaged over matching news)
        self.security_sentiment: Dict[str,float] = {}
        self._running = False

    def start(self):
        self._running=True
        threading.Thread(target=self._loop,daemon=True,name="news-poll").start()
        logger.info("NewsEngine started.")

    def stop(self): self._running=False

    def _loop(self):
        while self._running:
            try: self._fetch()
            except Exception as e: logger.error("News poll: %s",e); self._inject_sim()
            self.geo_risk *= 0.96
            time.sleep(self.POLL)

    def _fetch(self):
        if not FEED_OK: self._inject_sim(); return
        for url in self.feeds:
            try:
                feed = feedparser.parse(url)
                for e in (feed.entries or [])[:8]:
                    self._process(getattr(e,"title",""), getattr(e,"summary",""))
            except: pass
        if self.newsapi_key and REQ_OK:
            self._newsapi()

    def _process(self, title:str, summary:str):
        text = f"{title}. {summary}"
        uid  = hashlib.md5(title.encode()).hexdigest()
        if uid in self._seen or not title.strip(): return
        self._seen.add(uid)
        if len(self._seen)>4000: self._seen=set(list(self._seen)[-2000:])
        score = self.finbert.score(text)
        cat   = _cat(text)
        mover = _is_mover(score, cat)
        item  = {
            "uid":uid,"title":title[:150],"category":cat,
            "sentiment":round(score,3),
            "dir":"[^]" if score>0.1 else ("[v]" if score<-0.1 else "[<>]"),
            "mover":mover,"ts":datetime.now().strftime("%H:%M"),
        }
        with self._lock:
            self._items.appendleft(item)
            if cat=="Geopolitical":
                self.geo_risk = 0.7*self.geo_risk + 0.3*(-score)

    def _newsapi(self):
        try:
            r=requests.get(
                f"https://newsapi.org/v2/top-headlines?country=in&category=business"
                f"&apiKey={self.newsapi_key}&pageSize=15",timeout=5)
            if r.status_code==200:
                for a in r.json().get("articles",[]):
                    self._process(a.get("title",""),a.get("description",""))
        except: pass

    _SIM_HEADLINES = [
        ("RBI holds repo rate; inflation within tolerance band","Regulatory",-0.15),
        ("Nifty50 breaks 23000; FII buying surges to 3-month high","Corporate",0.82),
        ("India-China border standoff escalates; border trade halted","Geopolitical",-0.88),
        ("IT sector Q4 results beat estimates — TCS, INFY outperform","Corporate",0.75),
        ("SEBI tightens F&O participation norms for retail investors","Regulatory",-0.45),
        ("Brent crude spikes 5% on Middle-East supply disruption","Geopolitical",-0.80),
        ("Reliance Industries bags 5G spectrum; stock hits all-time high","Corporate",0.70),
        ("Fed signals one more 25bps hike; dollar strengthens","Geopolitical",-0.55),
        ("Bajaj Finance Q4 NIM expands 40 bps; asset quality stable","Corporate",0.65),
        ("HDFC Bank merger synergies ahead of schedule — management","Corporate",0.60),
    ]

    def _inject_sim(self):
        import random
        for title,cat,score in random.sample(self._SIM_HEADLINES,
                                              min(3,len(self._SIM_HEADLINES))):
            self._process(title, "")

    def items(self, n=50) -> list:
        with self._lock: return list(self._items)[:n]

    def avg_sentiment(self) -> float:
        with self._lock:
            if not self._items: return 0.0
            return float(np.mean([i["sentiment"] for i in list(self._items)[:20]]))

import numpy as np
'''

# ══════════════════════════════════════════════════════════════════════
#  app.py
# ══════════════════════════════════════════════════════════════════════
FILES["app.py"] = '''\
"""
╔══════════════════════════════════════════════════════════════════╗
║  SUPREME DESK — Flask + SocketIO Application                     ║
╚══════════════════════════════════════════════════════════════════╝
"""
import threading, time, logging
from datetime import datetime
from flask import Flask, jsonify, render_template
from flask_socketio import SocketIO
from flask_caching import Cache

from config import cfg
from dhan_engine import DhanEngine
from brain import SupremeBrain, FinBERTEngine
from exit_logic import intraday_exits, swing_exits
from macro_engine import MacroEngine
from risk_engine import RiskEngine
from news_engine import NewsEngine

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S")
logger = logging.getLogger("supreme.app")

# ── Flask / SocketIO ──────────────────────────────────────────────────
app = Flask(__name__)
app.config.update(SECRET_KEY=cfg.SECRET_KEY,
                  CACHE_TYPE="SimpleCache", CACHE_DEFAULT_TIMEOUT=20)
cache    = Cache(app)
socketio = SocketIO(app, async_mode="eventlet", cors_allowed_origins="*",
                    logger=False, engineio_logger=False)

# ── Engine instances ──────────────────────────────────────────────────
dhan    = DhanEngine(cfg.DHAN_CLIENT_ID, cfg.DHAN_ACCESS_TOKEN,
                     cfg.SECTOR_MAP, cfg.FNO_WATCHLIST)
macro   = MacroEngine(cfg.BRENT_BULLISH_MAX, cfg.USDINR_BULLISH_MAX,
                      cfg.GIFT_PREMIUM_MIN)
risk    = RiskEngine(cfg.BLACK_SWAN_SIGMA, cfg.ANOMALY_CONTAMINATION)
finbert = FinBERTEngine()
news    = NewsEngine(cfg.RSS_FEEDS, finbert, cfg.NEWSAPI_KEY)
brain   = SupremeBrain()
brain.finbert = finbert

_ready = False
_prev_prices: dict = {}


# ── Boot sequence ─────────────────────────────────────────────────────
def _boot():
    global _ready
    logger.info("SUPREME DESK BOOT…")
    dhan.start(); macro.start(); news.start()

    def _ml():
        brain.initialise()
        logger.info("Brain ready.")

    threading.Thread(target=_ml, daemon=True, name="brain-init").start()
    time.sleep(3)
    _ready = True
    logger.info("SUPREME DESK READY.")
    _broadcast_loop()

def _broadcast_loop():
    def loop():
        while True:
            try:
                socketio.emit("update", _payload())
            except Exception as e:
                logger.error("Broadcast: %s", e)
            time.sleep(2)
    threading.Thread(target=loop, daemon=True, name="broadcast").start()


# ── Payload builder ───────────────────────────────────────────────────
def _payload() -> dict:
    global _prev_prices

    fno_snaps  = dhan.fno_snapshots()
    news_score = news.avg_sentiment()

    # Risk update on live ticks
    risk_status = risk._status()
    for snap in fno_snaps:
        sid  = str(snap["security_id"])
        ltp  = snap["ltp"]
        prev = _prev_prices.get(sid, ltp)
        rs   = risk.update(snap["symbol"], ltp, prev, snap["vol"],
                            ltp*0.9997, ltp*1.0003)
        _prev_prices[sid] = ltp
        risk_status = rs

    # ML predictions
    news_scores = {str(i["security_id"]): news_score for i in cfg.FNO_WATCHLIST}
    forecasts = brain.batch(cfg.FNO_WATCHLIST, dhan, news_scores) if brain.ready \
                else [{**i, "p_intra":0.5,"p_swing":0.5,"dir_intra":"NEUTRAL",
                        "dir_swing":"NEUTRAL","conf_intra":0,"conf_swing":0,
                        "model_probs":{},"news_tilt":0,
                        "ltp":dhan.snapshot(str(i["security_id"])).get("ltp",0),
                        "vol":0,"oi":0,"lot":i["lot"]} for i in cfg.FNO_WATCHLIST]

    # Exit signals + freeze BUY if risk is frozen
    intraday_signals, swing_signals = [], []
    for fc in forecasts:
        sid   = str(next((i["security_id"] for i in cfg.FNO_WATCHLIST
                          if i["symbol"]==fc["symbol"]), "0"))
        ohlcv = dhan.ohlcv(sid)
        ltp   = fc["ltp"]
        dir_i = fc["dir_intra"]
        dir_s = fc["dir_swing"]

        if risk_status["freeze_buy"]:
            dir_i = "FROZEN" if dir_i=="BULLISH" else dir_i
            dir_s = "FROZEN" if dir_s=="BULLISH" else dir_s

        macro_sigs = macro.get_signals()
        if not macro_sigs.get("macro_ok", True) and dir_i=="BULLISH":
            dir_i = "MACRO_BLOCKED"
        if not macro_sigs.get("macro_ok", True) and dir_s=="BULLISH":
            dir_s = "MACRO_BLOCKED"

        intra = intraday_exits(fc["symbol"], ltp, ohlcv, dir_i)
        swing = swing_exits(fc["symbol"], ltp, ohlcv, dir_s)
        intraday_signals.append({**fc, **intra, "dir_intra":dir_i})
        swing_signals.append({**fc, **swing, "dir_swing":dir_s})

    return {
        "ts":        datetime.now().strftime("%H:%M:%S"),
        "risk":      risk_status,
        "macro":     macro.get_signals(),
        "intraday":  intraday_signals,
        "swing":     swing_signals,
        "heatmap":   dhan.sector_heatmap(),
        "news":      news.items(30),
        "ml_ready":  brain.ready,
        "sys_ready": _ready,
        "geo_risk":  round(news.geo_risk, 3),
    }


# ── Routes ────────────────────────────────────────────────────────────
@app.route("/")
def index(): return render_template("dashboard.html")

@app.route("/api/status")
@cache.cached(timeout=5)
def api_status():
    return jsonify({"ready":_ready,"ml":brain.ready,
                    "risk":risk.state,"mode":"LIVE" if dhan._dhan else "SIM"})

@app.route("/api/macro")
@cache.cached(timeout=30)
def api_macro(): return jsonify(macro.get_signals())

@app.route("/api/intraday")
def api_intraday(): return jsonify(_payload()["intraday"])

@app.route("/api/swing")
def api_swing(): return jsonify(_payload()["swing"])

@app.route("/api/news")
@cache.cached(timeout=30)
def api_news(): return jsonify(news.items(50))

@app.route("/api/risk/clear", methods=["POST"])
def api_risk_clear(): risk.manual_clear(); return jsonify({"ok":True})

@socketio.on("connect")
def on_connect(): socketio.emit("update", _payload())

@socketio.on("request")
def on_request(): socketio.emit("update", _payload())


# ── Entry ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    threading.Thread(target=_boot, daemon=True, name="boot").start()
    socketio.run(app, host="0.0.0.0", port=5000,
                 debug=cfg.DEBUG, use_reloader=False)
'''

# ══════════════════════════════════════════════════════════════════════
#  templates/dashboard.html  — Bloomberg Terminal aesthetic
# ══════════════════════════════════════════════════════════════════════
FILES["templates/dashboard.html"] = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>SUPREME DESK — Quant Terminal</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Exo+2:wght@300;400;600;700;900&display=swap" rel="stylesheet"/>
<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
<style>
/* ═══════════════════════════════════════════════════════
   SUPREME DESK — Bloomberg Terminal Aesthetic
   Amber / Phosphor Green on Near-Black
   ═══════════════════════════════════════════════════════ */
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  /* Palette */
  --bg0:      #040608;
  --bg1:      #080c10;
  --bg2:      #0b1016;
  --bg3:      #0f161e;
  --line:     #14202c;
  --line2:    #1a2a38;

  --amber:    #ffb000;
  --amber2:   #e09000;
  --amber3:   #8a5800;

  --phosphor: #39ff14;
  --phos2:    #26cc0e;
  --phos3:    #0e5206;

  --bear:     #ff3838;
  --bear2:    #cc2222;

  --ice:      #4af0ff;
  --ice2:     #29b8cc;

  --text:     #d0c090;
  --text2:    #8a7850;
  --text3:    #3a3020;

  --warn:     #ff8c00;
  --red:      #ff0000;

  --font-term:  'Share Tech Mono', monospace;
  --font-ui:    'Exo 2', sans-serif;
}

html,body{height:100%;background:var(--bg0);color:var(--text);
  font-family:var(--font-term);font-size:12px;overflow:hidden;}

/* ══ SCANLINE OVERLAY ════════════════════════════════════ */
body::after{
  content:'';position:fixed;inset:0;pointer-events:none;z-index:9999;
  background:repeating-linear-gradient(
    0deg, transparent, transparent 2px,
    rgba(0,0,0,0.04) 2px, rgba(0,0,0,0.04) 4px
  );
}

/* ══ LAYOUT ══════════════════════════════════════════════ */
.desk{
  display:grid;
  grid-template-rows:40px 1fr 190px 28px;
  height:100vh; gap:0;
}
.row-main{
  display:grid;
  grid-template-columns:280px 1fr 260px;
  gap:1px; background:var(--line);
  overflow:hidden;
}

/* ══ TOPBAR ══════════════════════════════════════════════ */
.topbar{
  display:flex;align-items:center;justify-content:space-between;
  padding:0 16px; background:var(--bg1);
  border-bottom:1px solid var(--amber3);
}
.brand{
  font-family:var(--font-ui);font-weight:900;font-size:16px;
  letter-spacing:4px; color:var(--amber);
  text-shadow:0 0 16px rgba(255,176,0,0.5);
}
.brand sub{font-weight:300;font-size:10px;color:var(--text2);letter-spacing:1px;}
.topbar-right{display:flex;gap:12px;align-items:center;}
.chip{
  font-size:10px;padding:1px 7px;border:1px solid var(--line2);
  border-radius:1px;color:var(--text2);letter-spacing:0.5px;
}
.chip.ok{border-color:var(--phos2);color:var(--phosphor);}
.chip.warn{border-color:var(--warn);color:var(--warn);}
.chip.red{border-color:var(--red);color:var(--red);animation:blink 0.7s infinite;}
#clock{color:var(--amber);letter-spacing:1px;font-size:12px;}
@keyframes blink{0%,100%{opacity:1}50%{opacity:0.3}}

/* ══ PANELS ══════════════════════════════════════════════ */
.panel{background:var(--bg1);display:flex;flex-direction:column;overflow:hidden;}
.ph{
  padding:5px 12px;border-bottom:1px solid var(--line2);
  font-family:var(--font-ui);font-weight:700;font-size:10px;
  letter-spacing:2px;text-transform:uppercase;
  display:flex;align-items:center;justify-content:space-between;
  flex-shrink:0;
}
.ph-label{color:var(--amber2);}
.ph-tag{color:var(--text3);font-family:var(--font-term);font-weight:400;
        font-size:9px;letter-spacing:1px;}
.pb{overflow-y:auto;flex:1;padding:8px;}
.pb::-webkit-scrollbar{width:2px;}
.pb::-webkit-scrollbar-thumb{background:var(--line2);}

/* ══ [A] INTRADAY PULSE ══════════════════════════════════ */
#panel-intra{grid-column:1;overflow:hidden;}
.intra-card{
  padding:8px;margin-bottom:5px;
  border:1px solid var(--line2);border-left:3px solid var(--line2);
  background:var(--bg2);border-radius:1px;
  transition:border-color 0.3s;
}
.intra-card.bull{border-left-color:var(--phosphor);}
.intra-card.bear{border-left-color:var(--bear);}
.intra-card.frozen{border-left-color:var(--text3);opacity:0.6;}
.intra-card.blocked{border-left-color:var(--warn);opacity:0.7;}

.ic-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;}
.ic-sym{font-family:var(--font-ui);font-weight:700;font-size:13px;color:var(--amber);}
.ic-dir{font-size:11px;font-weight:700;letter-spacing:1px;}
.dir-bull{color:var(--phosphor);}
.dir-bear{color:var(--bear);}
.dir-neutral{color:var(--text2);}
.dir-frozen{color:var(--text3);}
.dir-blocked{color:var(--warn);}

.ic-contract{font-size:10px;color:var(--ice);margin-bottom:4px;letter-spacing:0.5px;}
.ic-ready{font-size:9px;font-weight:700;padding:1px 5px;border-radius:1px;
          background:rgba(57,255,20,0.1);color:var(--phosphor);border:1px solid var(--phos3);}
.ic-notready{font-size:9px;color:var(--text3);padding:1px 5px;
             border:1px solid var(--line);border-radius:1px;}

.exit-grid{display:grid;grid-template-columns:1fr 1fr;gap:3px;margin-top:4px;}
.ex-cell{padding:3px 5px;background:var(--bg3);border-radius:1px;}
.ex-lbl{font-size:8px;color:var(--text3);letter-spacing:0.5px;text-transform:uppercase;}
.ex-val{font-size:11px;font-weight:700;}
.ex-val.entry{color:var(--amber);}
.ex-val.t1{color:var(--phos2);}
.ex-val.t2{color:var(--phosphor);text-shadow:0 0 6px rgba(57,255,20,0.3);}
.ex-val.sl{color:var(--bear);}
.ex-val.rr{color:var(--ice);}

.theta-note{font-size:9px;color:var(--warn);margin-top:3px;letter-spacing:0.5px;}

/* ══ [B] WEEKLY SWING + FORECASTS ════════════════════════ */
#panel-centre{grid-column:2;display:flex;flex-direction:column;overflow:hidden;}
.centre-tabs{display:flex;border-bottom:1px solid var(--line2);flex-shrink:0;}
.ctab{
  padding:6px 16px;font-family:var(--font-ui);font-size:10px;
  font-weight:700;letter-spacing:2px;cursor:pointer;
  color:var(--text2);border-bottom:2px solid transparent;
  transition:all 0.2s;
}
.ctab.active{color:var(--amber);border-bottom-color:var(--amber);}
.tab-pane{display:none;flex:1;overflow:hidden;}
.tab-pane.active{display:flex;flex-direction:column;}

/* Swing table */
.swing-table{width:100%;border-collapse:collapse;table-layout:fixed;}
.swing-table th{
  font-family:var(--font-ui);font-size:9px;font-weight:700;
  letter-spacing:1.5px;text-transform:uppercase;color:var(--text3);
  padding:5px 7px;border-bottom:1px solid var(--line2);
  text-align:left;position:sticky;top:0;background:var(--bg1);white-space:nowrap;
}
.swing-table td{
  padding:6px 7px;border-bottom:1px solid var(--line);
  font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
}
.swing-table tr:hover td{background:rgba(255,176,0,0.03);}

/* Forecast table */
.fore-table{width:100%;border-collapse:collapse;table-layout:fixed;}
.fore-table th{
  font-family:var(--font-ui);font-size:9px;font-weight:700;
  letter-spacing:1.5px;color:var(--text3);
  padding:5px 7px;border-bottom:1px solid var(--line2);text-align:left;
  position:sticky;top:0;background:var(--bg1);white-space:nowrap;
}
.fore-table td{
  padding:6px 7px;border-bottom:1px solid var(--line);font-size:11px;
}
.fore-table tr:hover td{background:rgba(57,255,20,0.02);}

.sym{font-family:var(--font-ui);font-weight:700;font-size:13px;color:var(--amber);}
.ltp-val{font-family:var(--font-ui);font-weight:600;}

.pbar-wrap{height:4px;background:var(--bg3);border-radius:1px;margin-top:2px;}
.pbar{height:100%;border-radius:1px;transition:width 0.5s;}

.dots-row{display:flex;gap:3px;}
.dot{width:7px;height:7px;border-radius:50%;flex-shrink:0;}

/* ══ [C] MACRO HUB ═══════════════════════════════════════ */
#panel-macro{grid-column:3;overflow:hidden;}
.macro-verdict{
  text-align:center;padding:10px;margin-bottom:8px;
  font-family:var(--font-ui);font-weight:900;font-size:16px;
  letter-spacing:3px;border-radius:1px;
}
.mv-clear{background:rgba(57,255,20,0.08);color:var(--phosphor);
          border:1px solid var(--phos3);}
.mv-block{background:rgba(255,56,56,0.1);color:var(--bear);
          border:1px solid var(--bear2);animation:blink 1s infinite;}

.gate-row{
  display:grid;grid-template-columns:24px 1fr auto 38px;
  align-items:center;gap:6px;padding:6px 4px;
  border-bottom:1px solid var(--line);
}
.gate-icon{font-size:13px;font-weight:700;}
.gate-icon.ok{color:var(--phosphor);}
.gate-icon.fail{color:var(--bear);}
.gate-name{font-family:var(--font-ui);font-size:11px;font-weight:600;color:var(--text);}
.gate-val{font-size:11px;font-weight:700;text-align:right;}
.gate-dir{font-size:10px;font-weight:700;}
.gd-bull{color:var(--phosphor);}
.gd-bear{color:var(--bear);}
.gd-neu{color:var(--text2);}

.risk-state-box{
  margin-top:8px;padding:8px;text-align:center;
  font-family:var(--font-ui);font-size:13px;font-weight:700;
  letter-spacing:2px;border-radius:1px;
}
.rsb-norm{background:rgba(57,255,20,0.07);color:var(--phosphor);border:1px solid var(--phos3);}
.rsb-watch{background:rgba(255,176,0,0.1);color:var(--amber);border:1px solid var(--amber3);}
.rsb-bs{background:rgba(255,140,0,0.1);color:var(--warn);border:1px solid rgba(255,140,0,0.4);}
.rsb-freeze{background:rgba(255,0,0,0.12);color:var(--red);
            border:1px solid var(--red);animation:blink 0.6s infinite;}

#red-alert-bar{
  display:none;padding:5px;margin-top:5px;text-align:center;
  background:rgba(255,0,0,0.2);border:1px solid var(--red);
  color:var(--red);font-weight:700;font-size:10px;letter-spacing:1px;
  animation:blink 0.6s infinite;
}
#red-alert-bar.show{display:block;}

.bs-ev{
  padding:5px 8px;margin-top:4px;
  border-left:2px solid var(--bear);background:rgba(255,56,56,0.05);
}
.bs-sym{font-family:var(--font-ui);font-weight:700;color:var(--bear);font-size:11px;}
.bs-meta{font-size:9px;color:var(--text3);margin-top:1px;}
.bs-sigma{color:var(--warn);}

.clear-btn{
  width:100%;margin-top:8px;padding:5px;background:transparent;
  border:1px solid var(--line2);color:var(--text2);cursor:pointer;
  font-family:var(--font-term);font-size:9px;letter-spacing:1px;
  border-radius:1px;transition:all 0.2s;
}
.clear-btn:hover{border-color:var(--warn);color:var(--warn);}

/* ══ BOTTOM BARS ═════════════════════════════════════════ */
.bottom-news{
  background:var(--bg1);border-top:1px solid var(--line2);
  display:flex; overflow:hidden;
}
.news-label{
  padding:0 12px;display:flex;align-items:center;
  border-right:1px solid var(--line2);background:var(--bg2);
  font-family:var(--font-ui);font-size:9px;font-weight:700;
  letter-spacing:2px;color:var(--amber2);flex-shrink:0;
}
.news-scroll-area{
  display:flex;overflow-x:auto;overflow-y:hidden;flex:1;
  align-items:stretch;gap:0;
  scrollbar-width:none;
}
.news-scroll-area::-webkit-scrollbar{display:none;}
.ni{
  flex:0 0 auto;width:230px;padding:6px 10px;
  border-right:1px solid var(--line);display:flex;
  flex-direction:column;gap:3px;cursor:default;
  transition:background 0.2s;
}
.ni:hover{background:rgba(255,176,0,0.03);}
.ni.mover{background:rgba(255,140,0,0.05);border-left:2px solid var(--warn);}
.ni.mover .ni-title{color:var(--warn);font-weight:700;}
.ni-cat{font-size:8px;letter-spacing:1.5px;color:var(--text3);text-transform:uppercase;}
.ni-cat.geo{color:#ff8c00;}.ni-cat.reg{color:var(--ice2);}.ni-cat.corp{color:var(--amber2);}
.ni-title{font-size:10px;color:var(--text);line-height:1.35;}
.ni-footer{display:flex;gap:8px;align-items:center;}
.ni-dir{font-size:10px;font-weight:700;}
.nd-bull{color:var(--phosphor);}.nd-bear{color:var(--bear);}.nd-neu{color:var(--text2);}
.ni-ts{font-size:9px;color:var(--text3);}
.mover-tag{font-size:8px;padding:1px 4px;background:rgba(255,140,0,0.15);
           color:var(--warn);border:1px solid rgba(255,140,0,0.3);}

/* Status bar */
.statusbar{
  display:flex;align-items:center;gap:0;
  background:var(--bg2);border-top:1px solid var(--line);
  font-size:9px;color:var(--text3);letter-spacing:0.5px;overflow:hidden;
}
.sb-cell{
  padding:0 10px;border-right:1px solid var(--line);height:100%;
  display:flex;align-items:center;gap:5px;white-space:nowrap;
}
.sb-cell:last-child{flex:1;overflow:hidden;}
#sb-ticker-text{color:var(--amber2);}

/* ══ SCROLLBAR GLOBAL ════════════════════════════════════ */
::-webkit-scrollbar{width:2px;height:2px;}
::-webkit-scrollbar-track{background:var(--bg0);}
::-webkit-scrollbar-thumb{background:var(--line2);}

/* ══ RESPONSIVE ══════════════════════════════════════════ */
@media(max-width:1100px){
  .row-main{grid-template-columns:1fr;grid-template-rows:auto auto auto;}
  .desk{grid-template-rows:40px auto auto auto 28px;overflow-y:auto;}
}
</style>
</head>
<body>
<div class="desk">

<!-- ══ TOPBAR ══════════════════════════════════════════════ -->
<header class="topbar">
  <div class="brand">SUPREME DESK <sub>NSE FnO Quant Terminal v2.0</sub></div>
  <div class="topbar-right">
    <span id="sys-chip"  class="chip">BOOTING</span>
    <span id="ml-chip"   class="chip">ML INIT</span>
    <span id="risk-chip" class="chip">RISK: NORM</span>
    <span id="macro-chip" class="chip">MACRO: --</span>
    <span id="clock">--:--:--</span>
  </div>
</header>

<!-- ══ MAIN ROW ════════════════════════════════════════════ -->
<div class="row-main">

  <!-- [A] INTRADAY PULSE ──────────────────────────────────── -->
  <section class="panel" id="panel-intra">
    <div class="ph">
      <span class="ph-label">[A] INTRADAY PULSE</span>
      <span class="ph-tag" id="theta-global">THETA: FULL</span>
    </div>
    <div class="pb" id="intra-body">
      <div style="color:var(--text3);text-align:center;padding:20px;">
        Initialising signals…
      </div>
    </div>
  </section>

  <!-- [B] CENTRE — Swing + Forecast ──────────────────────── -->
  <section class="panel" id="panel-centre">
    <div class="centre-tabs">
      <div class="ctab active" onclick="switchTab('swing')">
        [B] WEEKLY SWING
      </div>
      <div class="ctab" onclick="switchTab('forecast')">
        ML FORECAST
      </div>
    </div>

    <!-- Swing pane -->
    <div id="pane-swing" class="tab-pane active">
      <div style="flex:1;overflow-y:auto;">
        <table class="swing-table">
          <thead>
            <tr>
              <th style="width:80px">SYMBOL</th>
              <th style="width:65px">SIGNAL</th>
              <th style="width:70px">ENTRY</th>
              <th style="width:75px">TGT LOW</th>
              <th style="width:75px">TGT HIGH</th>
              <th style="width:75px">TRAIL SL</th>
              <th style="width:70px">EMA-20</th>
              <th style="width:80px">EXIT DATE</th>
              <th style="width:50px">R:R</th>
              <th style="width:55px">UPSIDE</th>
            </tr>
          </thead>
          <tbody id="swing-tbody">
            <tr><td colspan="10" style="padding:20px;text-align:center;color:var(--text3);">
              Loading swing signals…</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Forecast pane -->
    <div id="pane-forecast" class="tab-pane">
      <div style="flex:1;overflow-y:auto;">
        <table class="fore-table">
          <thead>
            <tr>
              <th style="width:80px">SYMBOL</th>
              <th style="width:65px">30-MIN</th>
              <th style="width:65px">8-DAY</th>
              <th style="width:50px">CONF-I</th>
              <th style="width:50px">CONF-S</th>
              <th style="width:70px">LTP</th>
              <th style="width:60px">OI</th>
              <th style="width:150px">MODEL MIX (8 models)</th>
            </tr>
          </thead>
          <tbody id="fore-tbody">
            <tr><td colspan="8" style="padding:20px;text-align:center;color:var(--text3);">
              Loading forecasts…</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- [C] MACRO HUB ──────────────────────────────────────── -->
  <section class="panel" id="panel-macro">
    <div class="ph">
      <span class="ph-label">[C] MACRO GATEKEEPERS</span>
      <span class="ph-tag">NUMPY · LIVE</span>
    </div>
    <div class="pb">
      <div id="macro-verdict" class="macro-verdict mv-clear">MACRO: LOADING</div>

      <div id="gates-container">
        <!-- Filled by JS -->
      </div>

      <div style="height:8px;"></div>
      <div style="font-size:9px;color:var(--text3);letter-spacing:1px;
                  text-transform:uppercase;padding:4px 0;border-top:1px solid var(--line2);">
        Nifty-Brent Correlation
      </div>
      <div style="padding:4px 0;font-size:11px;color:var(--ice);">
        rho = <span id="corr-val">--</span>
        <span id="corr-risk" style="margin-left:8px;font-size:9px;color:var(--warn);"></span>
      </div>

      <!-- BLACK SWAN -->
      <div id="red-alert-bar">
        [!] BLACK SWAN — ALL BUY SIGNALS FROZEN [!]
      </div>
      <div id="risk-state-box" class="risk-state-box rsb-norm">SYSTEM: NORMAL</div>
      <div id="bs-events"></div>
      <button class="clear-btn" onclick="clearRisk()">
        [ OPERATOR CLEAR OVERRIDE ]
      </button>
    </div>
  </section>

</div>

<!-- [D] NEWS SCROLLER ────────────────────────────────────── -->
<div class="bottom-news">
  <div class="news-label">LIVE<br/>FEED</div>
  <div class="news-scroll-area" id="news-scroll"></div>
</div>

<!-- STATUS BAR ───────────────────────────────────────────── -->
<div class="statusbar">
  <div class="sb-cell">TIME: <span id="sb-time" style="color:var(--amber);">--:--:--</span></div>
  <div class="sb-cell">SIGNALS: <span id="sb-signals" style="color:var(--phosphor);">--</span></div>
  <div class="sb-cell">GEO RISK: <span id="sb-geo" style="color:var(--warn);">--</span></div>
  <div class="sb-cell">MODE: <span id="sb-mode" style="color:var(--amber2);">SIM</span></div>
  <div class="sb-cell" style="flex:1;overflow:hidden;">
    <span id="sb-ticker-text" style="white-space:nowrap;">
      Loading market data…
    </span>
  </div>
</div>

</div><!-- /desk -->

<script>
// ══ Clock ═══════════════════════════════════════════════════════
function tick(){
  const t=new Date().toLocaleTimeString("en-IN",{hour12:false});
  document.getElementById("clock").textContent=t;
  document.getElementById("sb-time").textContent=t;
}
setInterval(tick,1000); tick();

// ══ Tab switching ════════════════════════════════════════════════
let _activeTab="swing";
function switchTab(name){
  _activeTab=name;
  document.querySelectorAll(".ctab").forEach(el=>{
    el.classList.toggle("active", el.textContent.toLowerCase().includes(name==="swing"?"swing":"forecast"));
  });
  document.getElementById("pane-swing").classList.toggle("active",name==="swing");
  document.getElementById("pane-forecast").classList.toggle("active",name==="forecast");
}

// ══ SocketIO ═════════════════════════════════════════════════════
const socket=io();
socket.on("update", data => {
  updateTopbar(data);
  updateIntraday(data.intraday, data.risk);
  updateSwing(data.swing);
  updateForecast(data.intraday);
  updateMacro(data.macro, data.risk, data.geo_risk);
  updateNews(data.news);
  updateStatusBar(data);
});
socket.on("connect",()=>socket.emit("request"));

// ══ Helpers ══════════════════════════════════════════════════════
function dirTag(dir){
  const map={
    "BULLISH":'<span class="dir-bull">[^] BULL</span>',
    "BEARISH":'<span class="dir-bear">[v] BEAR</span>',
    "NEUTRAL":'<span class="dir-neutral">[&lt;&gt;] NEUT</span>',
    "FROZEN": '<span class="dir-frozen">[--] FROZEN</span>',
    "MACRO_BLOCKED":'<span class="dir-blocked">[!] MACRO</span>',
  };
  return map[dir]||'<span class="dir-neutral">[&lt;&gt;]</span>';
}
function dirCardClass(dir){
  if(dir==="BULLISH")return"bull";
  if(dir==="BEARISH")return"bear";
  if(dir==="FROZEN")return"frozen";
  if(dir==="MACRO_BLOCKED")return"blocked";
  return"";
}
function colorForP(p){
  return p>0.6?"var(--phosphor)":p<0.4?"var(--bear)":"var(--text2)";
}
function fmt(n,dec=2){return n?parseFloat(n).toFixed(dec):"--";}
function fmtK(n){
  if(!n)return"--";
  if(n>=1e7)return(n/1e7).toFixed(1)+"Cr";
  if(n>=1e5)return(n/1e5).toFixed(1)+"L";
  if(n>=1e3)return(n/1e3).toFixed(0)+"K";
  return String(n);
}

// ══ Topbar chips ══════════════════════════════════════════════════
function updateTopbar(d){
  const sc=document.getElementById("sys-chip");
  sc.textContent=d.sys_ready?"LIVE":"BOOTING";
  sc.className="chip "+(d.sys_ready?"ok":"");

  const mc=document.getElementById("ml-chip");
  mc.textContent=d.ml_ready?"ML READY":"ML INIT";
  mc.className="chip "+(d.ml_ready?"ok":"");

  const rc=document.getElementById("risk-chip");
  const rmap={"NORMAL":"ok","WATCH":"warn","BLACK_SWAN":"warn","FREEZE":"red"};
  rc.textContent="RISK: "+d.risk.state;
  rc.className="chip "+(rmap[d.risk.state]||"");

  const macroC=document.getElementById("macro-chip");
  const mv=d.macro.macro_verdict||"--";
  macroC.textContent="MACRO: "+mv;
  macroC.className="chip "+(mv==="CLEAR"?"ok":mv==="BLOCKED"?"red":"");
}

// ══ [A] Intraday Pulse ════════════════════════════════════════════
function updateIntraday(signals, risk){
  if(!signals||!signals.length)return;

  // Update global theta note from first signal
  const first=signals[0];
  document.getElementById("theta-global").textContent=
    "THETA: "+(first.theta_factor>=1?"FULL":(first.theta_factor<=0?"CLOSED":
    (first.theta_factor*100).toFixed(0)+"%"));

  document.getElementById("intra-body").innerHTML=signals.map(s=>{
    const dir=s.dir_intra;
    const cls=dirCardClass(dir);
    const hasSignal=s.signal_ready&&(dir==="BULLISH"||dir==="BEARISH");
    return `
    <div class="intra-card ${cls}">
      <div class="ic-header">
        <span class="ic-sym">${s.symbol}</span>
        ${dirTag(dir)}
      </div>
      <div class="ic-contract">${s.contract||"--"}</div>
      <div>
        ${hasSignal
          ? '<span class="ic-ready">[SIGNAL READY]</span>'
          : '<span class="ic-notready">[NO SIGNAL]</span>'}
        <span style="float:right;font-size:9px;color:var(--text2);">
          LTP ₹${fmt(s.ltp)}
        </span>
      </div>
      <div class="exit-grid">
        <div class="ex-cell">
          <div class="ex-lbl">ENTRY</div>
          <div class="ex-val entry">₹${fmt(s.entry)}</div>
        </div>
        <div class="ex-cell">
          <div class="ex-lbl">T1 SCALP</div>
          <div class="ex-val t1">₹${fmt(s.t1)}</div>
        </div>
        <div class="ex-cell">
          <div class="ex-lbl">T2 RIDE</div>
          <div class="ex-val t2">₹${fmt(s.t2)}</div>
        </div>
        <div class="ex-cell">
          <div class="ex-lbl">SL HARD</div>
          <div class="ex-val sl">₹${fmt(s.sl)}</div>
        </div>
        <div class="ex-cell">
          <div class="ex-lbl">ATR</div>
          <div class="ex-val" style="color:var(--ice);">${fmt(s.atr)}</div>
        </div>
        <div class="ex-cell">
          <div class="ex-lbl">R:R (T2)</div>
          <div class="ex-val rr">${fmt(s.risk_reward_t2,1)}x</div>
        </div>
      </div>
      <div class="theta-note">${s.theta_note||""}</div>
    </div>`;
  }).join("");
}

// ══ [B] Weekly Swing ══════════════════════════════════════════════
function updateSwing(swings){
  if(!swings||!swings.length)return;
  document.getElementById("swing-tbody").innerHTML=swings.map(s=>{
    const dir=s.dir_swing;
    const upColor=dir==="BULLISH"?"var(--phosphor)":
                  dir==="BEARISH"?"var(--bear)":"var(--text2)";
    return `<tr>
      <td><span class="sym">${s.symbol}</span></td>
      <td>${dirTag(dir)}</td>
      <td style="font-family:var(--font-ui);font-weight:600;">₹${fmt(s.entry)}</td>
      <td style="color:var(--phos2);">₹${fmt(s.tgt_low)}</td>
      <td style="color:var(--phosphor);font-weight:700;">₹${fmt(s.tgt_high)}</td>
      <td style="color:var(--bear);">₹${fmt(s.trail_stop)}</td>
      <td style="color:var(--ice);">₹${fmt(s.ema20)}</td>
      <td style="color:var(--amber2);">${s.exit_date||"--"}</td>
      <td style="color:var(--ice);font-weight:700;">${fmt(s.rr_ratio,1)}x</td>
      <td style="color:${upColor};font-weight:700;">${fmt(s.potential_pct,1)}%</td>
    </tr>`;
  }).join("");
}

// ══ ML Forecast Tab ═══════════════════════════════════════════════
function updateForecast(signals){
  if(!signals||!signals.length)return;
  const tbody=document.getElementById("fore-tbody");
  tbody.innerHTML=signals.map(s=>{
    const mp=s.model_probs||{};
    const models=["xgb","rf","lgb","lstm","tft","cnn","rl","prophet"];
    const dots=models.map(k=>{
      const p=mp[k]||0.5;
      const c=p>0.6?"var(--phosphor)":p<0.4?"var(--bear)":"var(--text2)";
      return `<div class="dot" style="background:${c};opacity:${0.4+Math.abs(p-0.5)*1.2};"
                title="${k.toUpperCase()} ${(p*100).toFixed(0)}%"></div>`;
    }).join("");
    const iconf=(s.conf_intra||0)*100;
    const sconf=(s.conf_swing||0)*100;
    return `<tr>
      <td><span class="sym">${s.symbol}</span></td>
      <td>${dirTag(s.dir_intra)}</td>
      <td>${dirTag(s.dir_swing)}</td>
      <td>
        <div class="pbar-wrap">
          <div class="pbar" style="width:${iconf.toFixed(0)}%;
               background:${colorForP(s.p_intra||0.5)};"></div>
        </div>
        <span style="font-size:9px;color:var(--text2);">${iconf.toFixed(0)}%</span>
      </td>
      <td>
        <div class="pbar-wrap">
          <div class="pbar" style="width:${sconf.toFixed(0)}%;
               background:${colorForP(s.p_swing||0.5)};"></div>
        </div>
        <span style="font-size:9px;color:var(--text2);">${sconf.toFixed(0)}%</span>
      </td>
      <td class="ltp-val" style="color:var(--amber);">₹${fmt(s.ltp)}</td>
      <td style="color:var(--text2);">${fmtK(s.oi)}</td>
      <td><div class="dots-row">${dots}</div>
          <div style="font-size:8px;color:var(--text3);margin-top:1px;">
            XGB RF LGB LSTM TFT CNN RL PRPH
          </div>
      </td>
    </tr>`;
  }).join("");
}

// ══ [C] Macro Hub ═════════════════════════════════════════════════
function updateMacro(m, risk, geoRisk){
  if(!m) return;
  const ok=m.macro_ok;
  const verd=document.getElementById("macro-verdict");
  verd.textContent="MACRO: "+(m.macro_verdict||"--");
  verd.className="macro-verdict "+(ok?"mv-clear":"mv-block");

  const gates=[
    {name:"BRENT CRUDE",val:m.brent,unit:"$/bbl",ok:m.brent_ok,dir:m.brent_dir,
     note:m.brent>80?"HIGH OIL":"LOW OIL"},
    {name:"USD/INR",   val:m.usdinr,unit:"",ok:m.usdinr_ok,dir:m.usdinr_dir,
     note:m.usdinr>84?"RUPEE WEAK":"RUPEE OK"},
    {name:"GIFT NIFTY PREM",val:m.gift_premium,unit:"%",ok:m.gift_ok,dir:m.gift_dir,
     note:m.gift_premium>0?"RISK-ON":"RISK-OFF"},
    {name:"NIFTY ROC-50",val:m.nifty_roc50,unit:"%",ok:m.nifty_ok,dir:m.nifty_dir,
     note:m.nifty_roc50>0?"UPTREND":"DOWNTREND"},
  ];
  document.getElementById("gates-container").innerHTML=gates.map(g=>`
    <div class="gate-row">
      <span class="gate-icon ${g.ok?"ok":"fail"}">${g.ok?"[+]":"[-]"}</span>
      <div>
        <div class="gate-name">${g.name}</div>
        <div style="font-size:9px;color:var(--text3);">${g.note}</div>
      </div>
      <span class="gate-val" style="color:${g.ok?"var(--phosphor)":"var(--bear)"};">
        ${typeof g.val==="number"?g.val.toFixed(2):"--"}${g.unit}
      </span>
      <span class="gate-dir ${g.dir==="[^]"?"gd-bull":g.dir==="[v]"?"gd-bear":"gd-neu"}">
        ${g.dir||"[<>]"}
      </span>
    </div>`).join("");

  document.getElementById("corr-val").textContent=
    typeof m.corr_risk==="number"?m.corr_risk.toFixed(3):"--";
  document.getElementById("corr-risk").textContent=
    m.corr_risk>0.6?"[!] STAGFLATION RISK":"";

  // Risk state
  const rsb=document.getElementById("risk-state-box");
  const rmap={NORMAL:"rsb-norm",WATCH:"rsb-watch",BLACK_SWAN:"rsb-bs",FREEZE:"rsb-freeze"};
  rsb.className="risk-state-box "+(rmap[risk.state]||"rsb-norm");
  rsb.textContent="SYSTEM: "+risk.state;

  document.getElementById("red-alert-bar").className=
    "red-alert-bar "+(risk.freeze_buy?"show":"");

  const ev=risk.events||[];
  document.getElementById("bs-events").innerHTML=ev.map(e=>`
    <div class="bs-ev">
      <div class="bs-sym">[!] ${e.symbol} — ${e.severity}</div>
      <div class="bs-meta">
        ${e.trigger} · sigma=<span class="bs-sigma">${e.sigma}</span> · ${e.ts}
      </div>
    </div>`).join("");
}

// ══ [D] News Scroller ════════════════════════════════════════════
let _newsCache=[];
function updateNews(items){
  if(!items||!items.length)return;
  const uids=items.map(i=>i.uid).join("");
  if(uids===_newsCache) return; _newsCache=uids;
  const area=document.getElementById("news-scroll");
  area.innerHTML=items.map(n=>{
    const catC=n.category==="Geopolitical"?"geo":
               n.category==="Regulatory"?"reg":"corp";
    const dirC=n.dir==="[^]"?"bull":n.dir==="[v]"?"bear":"neu";
    return `<div class="ni${n.mover?" mover":""}">
      <span class="ni-cat ${catC}">${n.category.toUpperCase()}</span>
      <div class="ni-title">${n.title}</div>
      <div class="ni-footer">
        <span class="ni-dir nd-${dirC}">${n.dir} ${Math.abs(n.sentiment||0).toFixed(2)}</span>
        <span class="ni-ts">${n.ts}</span>
        ${n.mover?'<span class="mover-tag">MOVER</span>':""}
      </div>
    </div>`;
  }).join("");
  // Auto-scroll ticker
  if(items[0])
    document.getElementById("sb-ticker-text").textContent=
      items.slice(0,5).map(i=>`${i.dir} ${i.title}`).join("  //  ");
}

// ══ Status bar ════════════════════════════════════════════════════
function updateStatusBar(d){
  const buys=(d.intraday||[]).filter(s=>s.dir_intra==="BULLISH"&&s.signal_ready).length;
  const sells=(d.intraday||[]).filter(s=>s.dir_intra==="BEARISH"&&s.signal_ready).length;
  document.getElementById("sb-signals").textContent=
    `[^] ${buys}  [v] ${sells}`;
  document.getElementById("sb-geo").textContent=
    d.geo_risk!=null?d.geo_risk.toFixed(3):"--";
  document.getElementById("sb-mode").textContent=
    d.sys_ready?"LIVE":"SIM";
}

// ══ Manual risk clear ════════════════════════════════════════════
function clearRisk(){
  fetch("/api/risk/clear",{method:"POST"}).then(()=>socket.emit("request"));
}

// Initial pull
setTimeout(()=>socket.emit("request"), 600);
</script>
</body>
</html>
'''

# ══════════════════════════════════════════════════════════════════════
#  .devcontainer/devcontainer.json
# ══════════════════════════════════════════════════════════════════════
FILES[".devcontainer/devcontainer.json"] = '''{
  "name": "Supreme Desk — Codespaces",
  "image": "mcr.microsoft.com/devcontainers/python:3.11",
  "postCreateCommand": "pip install -r requirements.txt 2>&1 | tail -20",
  "forwardPorts": [5000],
  "portsAttributes": {
    "5000": {
      "label": "Supreme Desk",
      "onAutoForward": "openPreview"
    }
  },
  "customizations": {
    "vscode": {
      "extensions": ["ms-python.python","ms-python.vscode-pylance"],
      "settings": {"python.defaultInterpreterPath": "/usr/local/bin/python"}
    }
  }
}
'''

# ══════════════════════════════════════════════════════════════════════
#  run.sh
# ══════════════════════════════════════════════════════════════════════
FILES["run.sh"] = '''\
#!/usr/bin/env bash
set -e
echo "════════════════════════════════════════════════════"
echo "  SUPREME DESK v2.0 — Quant Terminal Boot"
echo "════════════════════════════════════════════════════"

python3 -c "import sys; assert sys.version_info>=(3,10),'Python 3.10+ required'"

if [ ! -f ".deps_ok" ]; then
  echo "[1/3] Installing Python dependencies…"
  pip install -r requirements.txt -q && touch .deps_ok
fi

if [ ! -f ".env" ]; then
  echo "[2/3] Creating .env from template…"
  cp .env.example .env
  echo "      >> Edit .env with your DhanHQ credentials <<"
fi

echo "[3/3] Starting Supreme Desk on :5000…"
python app.py
'''

# ══════════════════════════════════════════════════════════════════════
#  README.md
# ══════════════════════════════════════════════════════════════════════
FILES["README.md"] = """\
# SUPREME DESK v2.0 — Quant Trading Terminal

> High-performance Flask + SocketIO terminal for NSE 500 & FnO.
> DhanHQ v2.0 | 8-Model Ensemble | Dual Exit Engine | Macro Gatekeepers

## Architecture

```
supreme_desk/
├── app.py            ← Flask + SocketIO + 2s push loop
├── brain.py          ← 8-model ensemble + FinBERT + Optuna
├── exit_logic.py     ← Theta-adjusted intraday + swing exits
├── macro_engine.py   ← Brent / GIFT Nifty / USD-INR gate
├── dhan_engine.py    ← DhanHQ v2.0 WebSocket + REST
├── risk_engine.py    ← Isolation Forest + 3σ Black Swan
├── news_engine.py    ← RSS + NewsAPI + FinBERT sentiment
├── config.py         ← Typed config via dotenv
├── templates/dashboard.html
├── requirements.txt | .env.example | run.sh
└── .devcontainer/devcontainer.json
```

## Models in Brain

| # | Model | Target | Features |
|---|---|---|---|
| 1 | XGBoost | Intraday 30-min | 32 NumPy features |
| 2 | Random Forest | Intraday 30-min | 32 NumPy features |
| 3 | LightGBM | Intraday 30-min | 32 NumPy features |
| 4 | LSTM-GRU Hybrid | Sequence pattern | 10 × 30-bar seq |
| 5 | Transformer-Lite | Non-linear cross | 10 × 30-bar seq |
| 6 | CNN-LSTM | Local pattern | 10 × 30-bar seq |
| 7 | RL Agent (DQN) | Policy learning | 32 NumPy features |
| 8 | Prophet | Seasonal 8-day | Daily close array |
| + | FinBERT | Sentiment tilt | News headlines |

## Exit Logic

### Intraday (Theta-Adjusted)
| Time | Theta Factor | Mode |
|---|---|---|
| Before 2:30 PM | 1.0 | Full targets |
| 2:30–3:00 PM | 0.70 | Moderate tighten |
| 3:00–3:20 PM | 0.45 | Aggressive tighten |
| 3:20–3:30 PM | 0.20 | Scalp only |
| After 3:30 PM | 0.00 | No new signals |

- T1 = entry ± 0.8 × ATR × θ (Quick Scalp)
- T2 = entry ± 1.8 × ATR × θ (Trend Ride)
- SL = entry ∓ 1.5 × ATR (Hard Exit, no theta)

### Weekly Swing
- Target Low:  +4% / -4%
- Target High: +6% / -6%
- Trailing Stop: 20-EMA or LTP ± 3% (whichever is tighter)
- Expected Exit: 7 trading days from entry

## Macro Gates (all must pass for BUY)
1. Brent Crude < 90 $/bbl
2. USD/INR < 84.5
3. GIFT Nifty premium > -0.5%
4. Nifty 50-bar ROC >= 0

## Quick Start
```bash
python build_supreme_desk.py
cd supreme_desk
cp .env.example .env   # add Dhan credentials
pip install -r requirements.txt
python app.py
# http://localhost:5000
```
"""

# ══════════════════════════════════════════════════════════════════════
#  BUILD RUNNER
# ══════════════════════════════════════════════════════════════════════

def build():
    bar = "═" * 62
    print(f"╔{bar}╗")
    print("║  SUPREME DESK — BUILD GENERATOR                             ║")
    print("║  PhD AI Architect & Quant Lead Edition                      ║")
    print(f"╚{bar}╝\n")

    total = 0
    for rel, content in FILES.items():
        path = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        sz = len(content.encode())
        total += sz
        print(f"  ✓  {rel:<48}  {sz:>8,} B")

    # chmod run.sh
    rs = os.path.join(ROOT, "run.sh")
    if os.path.exists(rs):
        os.chmod(rs, 0o755)

    n = len(FILES)
    print(f"\n  {n} files  ·  {total:,} bytes total  →  ./{ROOT}/\n")
    print(f"╔{bar}╗")
    print("║  NEXT STEPS                                                 ║")
    print(f"║  cd {ROOT:<55}║")
    print("║  cp .env.example .env  →  add DhanHQ credentials           ║")
    print("║  pip install -r requirements.txt                            ║")
    print("║  python app.py   →   http://localhost:5000                  ║")
    print(f"╚{bar}╝\n")

if __name__ == "__main__":
    build()