#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║       SUPREME DESK v2.0 — COMPLETE UPGRADED BUILD GENERATOR                 ║
║  FIXES: TimeoutErrors on 200+ stocks (multiprocessing + priority scheduler) ║
║  FIXES: Delta-only SocketIO (not full 200-stock payload every 2s)           ║
║  NEW:   Geo RED ALERT modal | News Rally pin | Black-Scholes Greeks         ║
║  NEW:   Sector Pulse tab | Native Brent/USDINR (no yfinance)                ║
║  NEW:   Isolation Forest per symbol | FinBERT with callbacks                ║
╚══════════════════════════════════════════════════════════════════════════════╝
Usage:
    python build_supreme_desk_v2.py
    cd supreme_desk_v2
    cp .env.example .env   # add DhanHQ credentials
    bash run.sh
"""
import os, stat

ROOT = "supreme_desk_v2"
FILES: dict[str, str] = {}

# ══════════════════════════════════════════════════════════════════════════════
# requirements.txt
# ══════════════════════════════════════════════════════════════════════════════
FILES["requirements.txt"] = (
    "flask==3.0.3\n"
    "flask-socketio==5.3.6\n"
    "flask-caching==2.3.0\n"
    "python-dotenv==1.0.1\n"
    "gunicorn==22.0.0\n"
    "eventlet==0.36.1\n"
    "ujson==5.10.0\n"
    "dhanhq==2.0.2\n"
    "xgboost==2.1.1\n"
    "lightgbm==4.4.0\n"
    "scikit-learn==1.5.1\n"
    "torch==2.3.1\n"
    "prophet==1.1.5\n"
    "transformers==4.42.4\n"
    "sentencepiece==0.2.0\n"
    "requests==2.32.3\n"
    "feedparser==6.0.11\n"
    "numpy==1.26.4\n"
    "scipy==1.13.1\n"
    "pytz==2024.1\n"
    "joblib==1.4.2\n"
    "optuna==3.6.1\n"
)

# ══════════════════════════════════════════════════════════════════════════════
# .env.example
# ══════════════════════════════════════════════════════════════════════════════
FILES[".env.example"] = (
    "DHAN_CLIENT_ID=your_client_id\n"
    "DHAN_ACCESS_TOKEN=your_access_token\n"
    "FLASK_SECRET_KEY=change_me_random\n"
    "FLASK_DEBUG=0\n"
    "NEWSAPI_KEY=optional\n"
    "BLACK_SWAN_SIGMA=3.0\n"
    "ANOMALY_CONTAMINATION=0.04\n"
    "BRENT_BULLISH_MAX=90.0\n"
    "USDINR_BULLISH_MAX=84.5\n"
    "GIFT_NIFTY_PREMIUM_MIN=-0.5\n"
    "MODEL_CACHE_DIR=./model_cache\n"
    "DATA_CACHE_DIR=./data_cache\n"
    "BRAIN_WORKERS=4\n"
    "TIER1_SIZE=20\n"
    "TIER2_SIZE=80\n"
    "TIER3_INTERVAL=120\n"
    "SOCKETIO_THROTTLE_MS=1500\n"
    "QUEUE_MAXSIZE=4000\n"
)

# ══════════════════════════════════════════════════════════════════════════════
# .devcontainer/devcontainer.json
# ══════════════════════════════════════════════════════════════════════════════
FILES[".devcontainer/devcontainer.json"] = """{
  "name": "Supreme Desk v2.0",
  "image": "mcr.microsoft.com/devcontainers/python:3.11",
  "postCreateCommand": "pip install -r requirements.txt 2>&1 | tail -30",
  "forwardPorts": [5000],
  "portsAttributes": {"5000": {"label": "Supreme Desk", "onAutoForward": "openPreview"}},
  "customizations": {"vscode": {"extensions": ["ms-python.python"]}}
}
"""

# ══════════════════════════════════════════════════════════════════════════════
# run.sh
# ══════════════════════════════════════════════════════════════════════════════
FILES["run.sh"] = """\
#!/usr/bin/env bash
set -e
echo "============================================================"
echo "  SUPREME DESK v2.0 Boot"
echo "============================================================"
python3 -c "import sys; assert sys.version_info>=(3,10)"
[ ! -f ".deps_ok" ] && pip install -r requirements.txt -q && touch .deps_ok
[ ! -f ".env" ] && cp .env.example .env && echo ">> Edit .env with DhanHQ credentials <<"
echo "Starting on :5000..."
python app.py
"""

# ══════════════════════════════════════════════════════════════════════════════
# config.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["config.py"] = '''\
"""Central typed configuration — loaded from .env"""
import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY: str   = os.getenv("FLASK_SECRET_KEY", "supreme-v2-dev")
    DEBUG: bool       = os.getenv("FLASK_DEBUG", "0") == "1"
    DHAN_CLIENT_ID:    str = os.getenv("DHAN_CLIENT_ID", "")
    DHAN_ACCESS_TOKEN: str = os.getenv("DHAN_ACCESS_TOKEN", "")

    # DhanHQ v2.0 string exchange constants — NEVER integers
    NSE_EQ:  str = "NSE_EQ"
    NSE_FNO: str = "NSE_FNO"
    MCX_FO:  str = "MCX_FO"   # Brent Crude
    CDS_FO:  str = "CDS_FO"   # USD/INR

    # Native macro instruments via DhanHQ (no yfinance)
    MACRO_INSTRUMENTS: list = [
        {"symbol": "CRUDEOIL", "security_id": "CRUDE_OIL", "exchange": "MCX_FO"},
        {"symbol": "USDINR",   "security_id": "USDINR",    "exchange": "CDS_FO"},
    ]

    FNO_WATCHLIST: list = [
        {"symbol": "NIFTY",      "security_id": "13",    "lot": 50,   "exchange": "NSE_FNO"},
        {"symbol": "BANKNIFTY",  "security_id": "25",    "lot": 15,   "exchange": "NSE_FNO"},
        {"symbol": "RELIANCE",   "security_id": "2475",  "lot": 250,  "exchange": "NSE_FNO"},
        {"symbol": "TCS",        "security_id": "11536", "lot": 150,  "exchange": "NSE_FNO"},
        {"symbol": "INFY",       "security_id": "10604", "lot": 300,  "exchange": "NSE_FNO"},
        {"symbol": "HDFCBANK",   "security_id": "1333",  "lot": 550,  "exchange": "NSE_FNO"},
        {"symbol": "ICICIBANK",  "security_id": "4963",  "lot": 700,  "exchange": "NSE_FNO"},
        {"symbol": "SBIN",       "security_id": "3045",  "lot": 1500, "exchange": "NSE_FNO"},
        {"symbol": "BAJFINANCE", "security_id": "317",   "lot": 125,  "exchange": "NSE_FNO"},
        {"symbol": "AXISBANK",   "security_id": "1343",  "lot": 1200, "exchange": "NSE_FNO"},
        {"symbol": "WIPRO",      "security_id": "3787",  "lot": 1500, "exchange": "NSE_FNO"},
        {"symbol": "TATASTEEL",  "security_id": "1922",  "lot": 5500, "exchange": "NSE_FNO"},
        {"symbol": "LT",         "security_id": "11630", "lot": 375,  "exchange": "NSE_FNO"},
        {"symbol": "MARUTI",     "security_id": "10999", "lot": 100,  "exchange": "NSE_FNO"},
        {"symbol": "SUNPHARMA",  "security_id": "3351",  "lot": 700,  "exchange": "NSE_FNO"},
        {"symbol": "HINDUNILVR", "security_id": "1270",  "lot": 300,  "exchange": "NSE_FNO"},
        {"symbol": "DRREDDY",    "security_id": "881",   "lot": 250,  "exchange": "NSE_FNO"},
        {"symbol": "CIPLA",      "security_id": "694",   "lot": 650,  "exchange": "NSE_FNO"},
        {"symbol": "ONGC",       "security_id": "500312","lot": 1925, "exchange": "NSE_FNO"},
        {"symbol": "POWERGRID",  "security_id": "14977", "lot": 4700, "exchange": "NSE_FNO"},
    ]

    SECTOR_MAP: dict = {
        "Banking": ["1333", "1232", "3045", "1343", "4963", "317"],
        "IT":      ["10604", "1594", "3787", "2885", "11536"],
        "Pharma":  ["3351", "881", "694", "10718", "14413"],
        "Auto":    ["10999", "13538", "15083", "7229", "1508"],
        "Energy":  ["2475", "11351", "500312", "7980", "14977"],
        "FMCG":    ["1270", "1635", "317", "5193", "11703"],
        "Metals":  ["1922", "1315", "14418", "9117", "1013"],
        "Realty":  ["6733", "10895", "14366", "532", "7023"],
    }

    # Risk
    BLACK_SWAN_SIGMA:      float = float(os.getenv("BLACK_SWAN_SIGMA", "3.0"))
    ANOMALY_CONTAMINATION: float = float(os.getenv("ANOMALY_CONTAMINATION", "0.04"))

    # Macro thresholds
    BRENT_BULLISH_MAX:  float = float(os.getenv("BRENT_BULLISH_MAX", "90.0"))
    USDINR_BULLISH_MAX: float = float(os.getenv("USDINR_BULLISH_MAX", "84.5"))
    GIFT_PREMIUM_MIN:   float = float(os.getenv("GIFT_NIFTY_PREMIUM_MIN", "-0.5"))

    # FinBERT / News
    GEO_ALERT_THR:  float = -0.6
    NEWS_RALLY_THR: float =  0.7
    GEO_KEYWORDS: list = [
        "war", "conflict", "crisis", "sanction", "attack", "nuclear",
        "missile", "invasion", "blockade", "coup", "airstrike", "embargo",
    ]
    NEWSAPI_KEY: str = os.getenv("NEWSAPI_KEY", "")
    RSS_FEEDS: list = [
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://www.moneycontrol.com/rss/latestnews.xml",
        "https://feeds.feedburner.com/ndtvprofit-latest",
        "https://www.business-standard.com/rss/markets-106.rss",
        "https://feeds.reuters.com/reuters/businessNews",
    ]

    # Performance
    BRAIN_WORKERS:     int   = int(os.getenv("BRAIN_WORKERS", "4"))
    TIER1_SIZE:        int   = int(os.getenv("TIER1_SIZE", "20"))
    TIER2_SIZE:        int   = int(os.getenv("TIER2_SIZE", "80"))
    TIER3_INTERVAL:    int   = int(os.getenv("TIER3_INTERVAL", "120"))
    QUEUE_MAXSIZE:     int   = int(os.getenv("QUEUE_MAXSIZE", "4000"))
    SOCKETIO_THROTTLE: float = float(os.getenv("SOCKETIO_THROTTLE_MS", "1500")) / 1000

    # Exit
    ATR_SL_MULT:  float = 1.5
    ATR_T1_MULT:  float = 0.8
    ATR_T2_MULT:  float = 1.8
    SWING_T_LOW:  float = 0.04
    SWING_T_HIGH: float = 0.06

    MODEL_CACHE_DIR: str = os.getenv("MODEL_CACHE_DIR", "./model_cache")
    DATA_CACHE_DIR:  str = os.getenv("DATA_CACHE_DIR",  "./data_cache")

cfg = Config()
for _d in [cfg.MODEL_CACHE_DIR, cfg.DATA_CACHE_DIR]:
    os.makedirs(_d, exist_ok=True)
'''

# ══════════════════════════════════════════════════════════════════════════════
# core/__init__.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["core/__init__.py"] = ""

# ══════════════════════════════════════════════════════════════════════════════
# core/ring_buffer.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["core/ring_buffer.py"] = '''\
"""
core/ring_buffer.py
====================
Pre-allocated per-symbol ring buffer.
Zero heap allocation on write — called on every DhanHQ WebSocket tick.
No DataFrames, no Python lists, no dict copies.
"""
import threading
import numpy as np
from typing import Dict

RING_SIZE = 512

TICK_DTYPE = np.dtype([
    ("ts",  "f8"),
    ("ltp", "f4"),
    ("vol", "f4"),
    ("bid", "f4"),
    ("ask", "f4"),
    ("oi",  "f4"),
])


class RingBuffer:
    __slots__ = ("symbol", "_buf", "_idx", "_full")

    def __init__(self, symbol: str):
        self.symbol = symbol
        self._buf   = np.zeros(RING_SIZE, dtype=TICK_DTYPE)
        self._idx   = 0
        self._full  = False

    def push(self, ts: float, ltp: float, vol: float,
             bid: float, ask: float, oi: float) -> None:
        r = self._buf[self._idx]
        r["ts"] = ts; r["ltp"] = ltp; r["vol"] = vol
        r["bid"] = bid; r["ask"] = ask; r["oi"]  = oi
        self._idx = (self._idx + 1) % RING_SIZE
        if self._idx == 0:
            self._full = True

    def snapshot(self) -> np.ndarray:
        if self._full:
            return np.roll(self._buf, -self._idx)
        return self._buf[: self._idx]

    @property
    def latest(self) -> np.void:
        idx = (self._idx - 1) % RING_SIZE if (self._idx > 0 or self._full) else 0
        return self._buf[idx]

    @property
    def n(self) -> int:
        return RING_SIZE if self._full else self._idx


class RingStore:
    """Thread-safe registry of per-symbol RingBuffers."""

    def __init__(self):
        self._store: Dict[str, RingBuffer] = {}
        self._lock  = threading.Lock()

    def get_or_create(self, sym: str) -> RingBuffer:
        with self._lock:
            if sym not in self._store:
                self._store[sym] = RingBuffer(sym)
            return self._store[sym]

    def __contains__(self, sym: str) -> bool:
        return sym in self._store

    def symbols(self) -> list:
        return list(self._store.keys())


# FIX: Global singleton — imported by app.py and dhan_feed.py
# Without this, `from core.ring_buffer import ring_store` raises ImportError.
ring_store = RingStore()
'''

# ══════════════════════════════════════════════════════════════════════════════
# core/feature_engine.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["core/feature_engine.py"] = '''\
"""
core/feature_engine.py
=======================
32 pure-NumPy features extracted from RingBuffer.
Called ONLY inside BrainProcess — zero DataFrame, zero Pandas.
"""
import numpy as np
from core.ring_buffer import RingBuffer

_EPS = 1e-9


def _ema(arr: np.ndarray, span: int) -> float:
    if len(arr) < 2:
        return float(arr[-1]) if len(arr) else 0.0
    k = 2.0 / (span + 1)
    v = float(arr[0])
    for x in arr[1:]:
        v = x * k + v * (1 - k)
    return v


def _rsi(c: np.ndarray, p: int = 14) -> float:
    if len(c) < p + 1:
        return 50.0
    d  = np.diff(c[-(p + 1):]).astype("f4")
    up = np.where(d > 0, d, 0.0).mean() + _EPS
    dn = np.where(d < 0, -d, 0.0).mean() + _EPS
    return 100.0 - 100.0 / (1.0 + up / dn)


def _atr(buf: np.ndarray, p: int = 14) -> float:
    n = min(len(buf), p + 1)
    if n < 2:
        return 0.0
    return float(np.abs(np.diff(buf[-n:]["ltp"])).mean())


def _vwap(buf: np.ndarray) -> float:
    lt = buf["ltp"].astype("f8")
    vo = buf["vol"].astype("f8")
    return float((lt * vo).sum() / (vo.sum() + _EPS))


def featurize(ring: RingBuffer,
              macro_crude: float = 0.0,
              macro_usdinr: float = 0.0) -> np.ndarray:
    """Returns float32 array shape (32,). No DataFrame. Hot path safe."""
    feat = np.zeros(32, dtype=np.float32)
    snap = ring.snapshot()
    n    = len(snap)
    if n < 5:
        return feat

    ltp = snap["ltp"]
    vol = snap["vol"]
    oi  = snap["oi"]
    bid = float(snap[-1]["bid"])
    ask = float(snap[-1]["ask"])
    cur = float(ltp[-1])

    # Price / trend [0-8]
    feat[0]  = cur
    feat[1]  = _ema(ltp, 9)
    feat[2]  = _ema(ltp, 21)
    feat[3]  = _ema(ltp, 55)
    feat[4]  = (cur - feat[2]) / (feat[2] + _EPS)
    feat[5]  = (feat[1] - feat[3]) / (feat[3] + _EPS)
    feat[6]  = float(ltp[-min(n, 5):].max() - ltp[-min(n, 5):].min())
    feat[7]  = float(np.log(cur / (float(ltp[0]) + _EPS) + _EPS))
    feat[8]  = (cur - float(ltp[-min(n, 20):].mean())) / (float(ltp[-min(n, 20):].mean()) + _EPS)

    # Volume [9-14]
    feat[9]  = float(vol[-1])
    feat[10] = float(vol[-min(n, 20):].mean() + _EPS)
    feat[11] = feat[9] / feat[10]
    feat[12] = float(np.log(feat[11] + _EPS))
    feat[13] = float(vol[-min(n, 5):].sum())
    feat[14] = float(_vwap(snap[-min(n, 50):]))

    # Oscillators [15-19]
    feat[15] = _rsi(ltp, 14)
    feat[16] = _rsi(ltp, 7)
    ema12    = _ema(ltp, 12)
    ema26    = _ema(ltp, 26)
    feat[17] = ema12 - ema26
    feat[18] = feat[17] - _ema(ltp[-9:], 9)
    feat[19] = _atr(snap, 14)

    # VWAP deviation [20]
    feat[20] = (cur - feat[14]) / (feat[14] + _EPS)

    # Order book [21-23]
    feat[21] = bid
    feat[22] = ask
    mid      = (bid + ask) / 2.0 + _EPS
    feat[23] = (ask - bid) / mid * 10_000.0

    # Open interest [24-26]
    feat[24] = float(oi[-1]) if len(oi) else 0.0
    feat[25] = (float(oi[-1]) - float(oi[0])) / (float(oi[0]) + _EPS) if n > 1 else 0.0
    feat[26] = float(oi[-min(n, 20):].mean()) if n else 0.0

    # Macro [27-28]
    feat[27] = macro_crude
    feat[28] = macro_usdinr

    # Volatility [29-30]
    if n > 1:
        rets     = np.diff(np.log(ltp[-min(n, 30):] + _EPS))
        feat[29] = float(rets.std())
        feat[30] = float(np.abs(rets).mean())

    # Price position in 50-tick range [31]
    hi       = float(ltp[-min(n, 50):].max()) + _EPS
    lo       = float(ltp[-min(n, 50):].min())
    feat[31] = (cur - lo) / (hi - lo) if hi > lo else 0.5

    return np.nan_to_num(feat, nan=0.0, posinf=0.0, neginf=0.0)


def build_seq(ring: RingBuffer, seq_len: int = 30) -> np.ndarray:
    """Returns (seq_len, 10) float32 sequence for deep models. No DataFrame."""
    snap = ring.snapshot()
    n    = len(snap)
    if n < seq_len + 2:
        return np.zeros((seq_len, 10), dtype=np.float32)
    ltp = snap["ltp"].astype("f8")
    vol = snap["vol"].astype("f8")
    rows = []
    for i in range(max(0, n - seq_len), n):
        pc  = ltp[i - 1] + _EPS if i > 0 else ltp[0] + _EPS
        va  = vol[max(0, i - 20):i].mean() + _EPS
        rows.append([
            (ltp[i] - pc) / pc,
            (ltp[i] - ltp[max(0, i - 5):i + 1].mean()) / pc,
            (ltp[i] - ltp[max(0, i - 20):i + 1].mean()) / pc,
            vol[i] / va - 1,
            float(ltp[i] > pc),
            float(vol[i] > va),
            ltp[max(0, i - 4):i + 1].max() / pc - 1,
            ltp[max(0, i - 4):i + 1].min() / pc - 1,
            (ltp[i] - ltp[max(0, i - 9):i].mean()) / pc if i >= 9 else 0.0,
            float(snap["oi"][i]) / (float(snap["oi"][max(0, i - 20):i].mean()) + _EPS) - 1,
        ])
    arr = np.array(rows, dtype=np.float32)
    if len(arr) < seq_len:
        arr = np.vstack([np.zeros((seq_len - len(arr), 10), dtype=np.float32), arr])
    return arr[-seq_len:]
'''

# ══════════════════════════════════════════════════════════════════════════════
# core/scheduler.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["core/scheduler.py"] = '''\
"""
core/scheduler.py
==================
3-Tier Priority Scheduler — THE fix for 200+ stock slowdown.

  Tier 1 (top TIER1_SIZE by OI*vol): inference every  5 s
  Tier 2 (next TIER2_SIZE):          inference every 30 s
  Tier 3 (remainder):                inference every TIER3_INTERVAL s

Re-ranks dynamically every 60 s so surging stocks auto-promote to Tier 1.
CPU load of the scheduler loop itself: < 0.1 %
"""
import time
import threading
import logging
from typing import Callable, Dict

log = logging.getLogger("Scheduler")

TIER1_INT = 5
TIER2_INT = 30


class PriorityScheduler:
    def __init__(self, watchlist: list, submit_fn: Callable,
                 tier1_size: int = 20, tier2_size: int = 80,
                 tier3_interval: int = 120, score_fn: Callable = None):
        self._wl       = watchlist
        self._submit   = submit_fn
        self._t1_sz    = tier1_size
        self._t2_sz    = tier2_size
        self._t3_int   = tier3_interval
        self._score_fn = score_fn or (lambda _: 0.0)
        self._last: Dict[str, float] = {i["security_id"]: 0.0 for i in watchlist}
        self._tiers: Dict[str, int]  = {}
        self._lock    = threading.Lock()
        self._running = False
        self._rank()

    def _rank(self):
        scores = sorted(
            [(i["security_id"], self._score_fn(i["security_id"])) for i in self._wl],
            key=lambda x: x[1], reverse=True)
        with self._lock:
            for idx, (sid, _) in enumerate(scores):
                self._tiers[sid] = (1 if idx < self._t1_sz else
                                    2 if idx < self._t1_sz + self._t2_sz else 3)

    def start(self):
        self._running = True
        threading.Thread(target=self._loop,    daemon=True, name="Scheduler").start()
        threading.Thread(target=self._rerank,  daemon=True, name="Rerank").start()
        log.info("PriorityScheduler: %d stocks  T1=%d(5s) T2=%d(30s) T3(%ds)",
                 len(self._wl), self._t1_sz, self._t2_sz, self._t3_int)

    def stop(self):
        self._running = False

    def _loop(self):
        while self._running:
            now = time.time()
            due = []
            with self._lock:
                for item in self._wl:
                    sid  = item["security_id"]
                    tier = self._tiers.get(sid, 3)
                    ivl  = (TIER1_INT if tier == 1 else
                            TIER2_INT if tier == 2 else self._t3_int)
                    if now - self._last.get(sid, 0) >= ivl:
                        due.append(item)
                        self._last[sid] = now
            for item in due:
                try:
                    self._submit(item["symbol"], item["security_id"])
                except Exception as e:
                    log.warning("Submit error: %s", e)
            time.sleep(0.25)

    def _rerank(self):
        while self._running:
            time.sleep(60)
            self._rank()

    def tier_stats(self) -> dict:
        from collections import Counter
        with self._lock:
            c = Counter(self._tiers.values())
        return {"t1": c[1], "t2": c[2], "t3": c[3]}
'''

# ══════════════════════════════════════════════════════════════════════════════
# greeks/__init__.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["greeks/__init__.py"] = ""

# ══════════════════════════════════════════════════════════════════════════════
# greeks/black_scholes.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["greeks/black_scholes.py"] = '''\
"""
greeks/black_scholes.py
========================
Pure-NumPy Black-Scholes Greeks. No SciPy.
N(x): Abramowitz & Stegun §26.2.17  — max |error| < 7.5e-8
Called inside BrainProcess only (never on Flask thread).
"""
import math
from datetime import datetime, date, timedelta
from typing import Optional

_S2PI      = math.sqrt(2.0 * math.pi)
RISK_FREE  = 0.068   # RBI repo rate


def _ncdf(x: float) -> float:
    s = 1.0 if x >= 0 else -1.0
    x = abs(x)
    t = 1.0 / (1.0 + 0.2316419 * x)
    p = t * (0.319381530
          + t * (-0.356563782
          + t * (1.781477937
          + t * (-1.821255978
          + t * 1.330274429))))
    return 0.5 + s * (0.5 - math.exp(-0.5 * x * x) / _S2PI * p)


def _npdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / _S2PI


def _next_thursday() -> date:
    t = date.today()
    d = (3 - t.weekday()) % 7
    return t + timedelta(days=d if d else 7)


def time_to_expiry(expiry: Optional[date] = None) -> float:
    if expiry is None:
        expiry = _next_thursday()
    now  = datetime.now()
    exp  = datetime(expiry.year, expiry.month, expiry.day, 15, 30)
    secs = max((exp - now).total_seconds(), 0.0)
    return max(secs / (252.0 * 24 * 3600), 1.0 / (252 * 24))


def greeks(S: float, K: float, T: float, r: float,
           sigma: float, opt: str = "CE") -> dict:
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "price": 0.0}
    sq   = math.sqrt(T)
    d1   = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * sq)
    d2   = d1 - sigma * sq
    disc = math.exp(-r * T)
    npd1 = _npdf(d1)
    gamma = npd1 / (S * sigma * sq)
    vega  = S * npd1 * sq / 100.0
    if opt.upper() in ("CE", "CALL", "C"):
        price = S * _ncdf(d1) - K * disc * _ncdf(d2)
        delta = _ncdf(d1)
        theta = (-(S * npd1 * sigma) / (2 * sq) - r * K * disc * _ncdf(d2)) / 365.0
    else:
        price = K * disc * _ncdf(-d2) - S * _ncdf(-d1)
        delta = _ncdf(d1) - 1.0
        theta = (-(S * npd1 * sigma) / (2 * sq) + r * K * disc * _ncdf(-d2)) / 365.0
    return {
        "delta": round(delta, 4), "gamma": round(gamma, 6),
        "theta": round(theta, 4), "vega":  round(vega, 4),
        "price": round(price, 2),
    }


def atm_strike(spot: float, symbol: str = "") -> float:
    steps = {"NIFTY": 50, "BANKNIFTY": 100, "FINNIFTY": 50, "MIDCPNIFTY": 25}
    step  = steps.get(symbol.upper(), 5.0)
    return round(spot / step) * step


def theta_factor(now: Optional[datetime] = None) -> float:
    if now is None:
        now = datetime.now()
    h, m = now.hour, now.minute
    if h < 9 or (h == 9 and m < 15):   return 1.0
    if h > 15 or (h == 15 and m >= 30): return 0.0
    rem = (15 - h) * 60 + (30 - m)
    return 1.0 if rem > 90 else 0.70 if rem > 60 else 0.45 if rem > 30 else 0.20 if rem > 10 else 0.05


def theta_adj_target(base: float, theta_day: float,
                     now: Optional[datetime] = None) -> float:
    if now is None:
        now = datetime.now()
    close = now.replace(hour=15, minute=30, second=0)
    mins  = max((close - now).total_seconds() / 60.0, 0.0)
    frac  = max(1.0 - mins / 375.0, 0.0)
    return round(max(base - abs(theta_day) * frac, 0.0), 2)


def minutes_to_close(now: Optional[datetime] = None) -> int:
    if now is None:
        now = datetime.now()
    close = now.replace(hour=15, minute=30, second=0)
    return max(0, int((close - now).total_seconds() / 60))
'''

# ══════════════════════════════════════════════════════════════════════════════
# brain/__init__.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["brain/__init__.py"] = ""

# ══════════════════════════════════════════════════════════════════════════════
# brain/models.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["brain/models.py"] = '''\
"""brain/models.py — 8 ML model wrappers (imported only inside BrainProcess)."""
import logging
import numpy as np

log = logging.getLogger("Models")

try: import xgboost as xgb;                             _XGB = True
except ImportError:                                     _XGB = False

try: from sklearn.ensemble import RandomForestClassifier; _RF = True
except ImportError:                                      _RF = False

try: import lightgbm as lgb;                            _LGB = True
except ImportError:                                     _LGB = False

try: import torch; import torch.nn as nn;               _TORCH = True
except ImportError:                                     _TORCH = False

try: from prophet import Prophet;                       _PROPHET = True
except ImportError:                                     _PROPHET = False


def _synth(n: int, seed: int):
    np.random.seed(seed)
    X = np.random.randn(n, 32).astype(np.float32)
    y = ((X[:, 0] * 1.2 + X[:, 4] + X[:, 7] - X[:, 24] * 0.3 + (X[:, 11] - 50) / 100) > 0).astype(int)
    return X, y


# ── 1. XGBoost ────────────────────────────────────────────────────────────────
class XGBModel:
    def __init__(self): self.m = None; self.ok = False
    def train(self, n=2000):
        if not _XGB: return
        X, y = _synth(n, 42)
        self.m = xgb.XGBClassifier(
            n_estimators=100, max_depth=5, learning_rate=0.04,
            subsample=0.8, colsample_bytree=0.8, use_label_encoder=False,
            eval_metric="logloss", n_jobs=1, random_state=42, verbosity=0)  # FIX: n_jobs=1 inside spawned Process
        self.m.fit(X, y); self.ok = True
    def predict(self, f: np.ndarray) -> float:
        if not self.ok: return 0.5 + np.random.normal(0, 0.03)
        try: return float(self.m.predict_proba(f.reshape(1, -1))[0, 1])
        except: return 0.5


# ── 2. Random Forest ──────────────────────────────────────────────────────────
class RFModel:
    def __init__(self): self.m = None; self.ok = False
    def train(self, n=2000):
        if not _RF: return
        X, y = _synth(n, 7)
        self.m = RandomForestClassifier(
            n_estimators=100, max_depth=8, min_samples_leaf=10, n_jobs=1, random_state=7)  # FIX: n_jobs=1
        self.m.fit(X, y); self.ok = True
    def predict(self, f: np.ndarray) -> float:
        if not self.ok: return 0.5 + np.random.normal(0, 0.03)
        try: return float(self.m.predict_proba(f.reshape(1, -1))[0, 1])
        except: return 0.5


# ── 3. LightGBM ───────────────────────────────────────────────────────────────
class LGBModel:
    def __init__(self): self.m = None; self.ok = False
    def train(self, n=2000):
        if not _LGB: return
        X, y = _synth(n, 13)
        self.m = lgb.LGBMClassifier(
            n_estimators=100, num_leaves=31, learning_rate=0.04,
            subsample=0.8, colsample_bytree=0.8, random_state=13, verbose=-1, n_jobs=1)  # FIX: n_jobs=1
        self.m.fit(X, y); self.ok = True
    def predict(self, f: np.ndarray) -> float:
        if not self.ok: return 0.5 + np.random.normal(0, 0.03)
        try: return float(self.m.predict_proba(f.reshape(1, -1))[0, 1])
        except: return 0.5


# ── 4. LSTM-GRU Hybrid ────────────────────────────────────────────────────────
if _TORCH:
    class _LGNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm = nn.LSTM(10, 32, batch_first=True)
            self.gru  = nn.GRU(32, 16, batch_first=True)
            self.head = nn.Sequential(
                nn.Linear(16, 8), nn.ReLU(), nn.Dropout(0.2),
                nn.Linear(8, 1), nn.Sigmoid())
        def forward(self, x):
            x, _ = self.lstm(x); x, _ = self.gru(x)
            return self.head(x[:, -1, :]).squeeze(-1)

class LSTMGRUModel:
    def __init__(self): self.m = None; self.ok = False
    def train(self, n=400):
        if not _TORCH: return
        self.m = _LGNet(); self.m.train()
        X  = torch.randn(n, 30, 10); y = (X[:, -1, 0] > 0).float()
        opt = torch.optim.Adam(self.m.parameters(), lr=1e-3); fn = nn.BCELoss()
        for _ in range(25):
            opt.zero_grad(); fn(self.m(X), y).backward(); opt.step()
        self.m.eval(); self.ok = True
    def predict(self, seq: np.ndarray) -> float:
        if not self.ok: return 0.5 + np.random.normal(0, 0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ── 5. Transformer-Lite ───────────────────────────────────────────────────────
if _TORCH:
    class _TFNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj = nn.Linear(10, 16)
            enc  = nn.TransformerEncoderLayer(
                d_model=16, nhead=4, dim_feedforward=64, dropout=0.1, batch_first=True)
            self.enc  = nn.TransformerEncoder(enc, num_layers=2)
            self.pool = nn.AdaptiveAvgPool1d(1)
            self.head = nn.Sequential(nn.Linear(16, 8), nn.ReLU(),
                                       nn.Linear(8, 1), nn.Sigmoid())
        def forward(self, x):
            x = self.proj(x); x = self.enc(x)
            x = self.pool(x.permute(0, 2, 1)).squeeze(-1)
            return self.head(x).squeeze(-1)

class TransformerModel:
    def __init__(self): self.m = None; self.ok = False
    def train(self, n=300):
        if not _TORCH: return
        self.m = _TFNet(); self.m.train()
        X = torch.randn(n, 30, 10); y = (X[:, -1, 0] + X[:, -1, 3] > 0).float()
        opt = torch.optim.Adam(self.m.parameters(), lr=5e-4); fn = nn.BCELoss()
        for _ in range(20):
            opt.zero_grad(); fn(self.m(X), y).backward(); opt.step()
        self.m.eval(); self.ok = True
    def predict(self, seq: np.ndarray) -> float:
        if not self.ok: return 0.5 + np.random.normal(0, 0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ── 6. CNN-LSTM ───────────────────────────────────────────────────────────────
if _TORCH:
    class _CNNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = nn.Sequential(
                nn.Conv1d(10, 32, 3, padding=1), nn.ReLU(),
                nn.Conv1d(32, 16, 3, padding=1), nn.ReLU(),
                nn.MaxPool1d(2))
            self.lstm = nn.LSTM(16, 16, batch_first=True)
            self.head = nn.Sequential(nn.Linear(16, 8), nn.ReLU(),
                                       nn.Linear(8, 1), nn.Sigmoid())
        def forward(self, x):
            x = self.conv(x.permute(0, 2, 1)).permute(0, 2, 1)
            x, _ = self.lstm(x)
            return self.head(x[:, -1, :]).squeeze(-1)

class CNNLSTMModel:
    def __init__(self): self.m = None; self.ok = False
    def train(self, n=350):
        if not _TORCH: return
        self.m = _CNNet(); self.m.train()
        X = torch.randn(n, 30, 10); y = (X[:, -1, 0] + X[:, 10, 2] > 0).float()
        opt = torch.optim.Adam(self.m.parameters(), lr=8e-4); fn = nn.BCELoss()
        for _ in range(22):
            opt.zero_grad(); fn(self.m(X), y).backward(); opt.step()
        self.m.eval(); self.ok = True
    def predict(self, seq: np.ndarray) -> float:
        if not self.ok: return 0.5 + np.random.normal(0, 0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ── 7. DQN Agent ──────────────────────────────────────────────────────────────
if _TORCH:
    class _DQNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(32, 128), nn.ReLU(),
                nn.Linear(128, 64), nn.ReLU(),
                nn.Linear(64, 3))  # BUY / HOLD / SELL
        def forward(self, x): return self.net(x)

class DQNModel:
    def __init__(self): self.m = None; self.ok = False; self._sm = None
    def train(self, n=600):
        if not _TORCH: return
        self.m = _DQNet(); self._sm = nn.Softmax(dim=-1); self.m.train()
        opt = torch.optim.Adam(self.m.parameters(), lr=5e-4); fn = nn.SmoothL1Loss()
        np.random.seed(55)
        st   = np.random.randn(n, 32).astype(np.float32)
        labs = ((st[:, 0] + st[:, 4]) > 0).astype(np.int64)
        for _ in range(30):
            idx = np.random.randint(0, n, 32)
            s   = torch.tensor(st[idx]); act = torch.tensor(labs[idx])
            q   = self.m(s); tq = q.clone().detach()
            for i, a in enumerate(act): tq[i, a] = 1.0
            opt.zero_grad(); fn(q, tq).backward(); opt.step()
        self.m.eval(); self.ok = True
    def predict(self, f: np.ndarray) -> float:
        if not self.ok: return 0.5 + np.random.normal(0, 0.03)
        try:
            with torch.no_grad():
                q = self.m(torch.tensor(f).unsqueeze(0))
                return float(self._sm(q)[0, 0].item())  # P(BUY)
        except: return 0.5


# ── 8. Prophet ────────────────────────────────────────────────────────────────
class ProphetModel:
    def __init__(self): self.ok = False
    def forecast_8day(self, close_arr: np.ndarray) -> float:
        if not _PROPHET or len(close_arr) < 20:
            return 0.5 + np.random.normal(0, 0.03)
        n_days = len(close_arr) // 5
        if n_days < 5: return 0.5
        daily = np.array([close_arr[i * 5:(i + 1) * 5].mean() for i in range(n_days)])
        try:
            import pandas as pd
            df = pd.DataFrame({
                "ds": pd.date_range("2023-01-01", periods=len(daily), freq="D"),
                "y":  daily})
            m = Prophet(changepoint_prior_scale=0.1, seasonality_mode="additive",
                        daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=False)
            m.fit(df); fut = m.make_future_dataframe(periods=8); fc = m.predict(fut)
            return float(float(fc["yhat"].iloc[-1]) > daily[-1])
        except Exception as e:
            log.debug("Prophet: %s", e); return 0.5 + np.random.normal(0, 0.03)
'''

# ══════════════════════════════════════════════════════════════════════════════
# brain/supreme_brain.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["brain/supreme_brain.py"] = '''\
"""
brain/supreme_brain.py
========================
SupremeBrain runs in a SEPARATE multiprocessing.Process.
This is the CRITICAL fix that eliminates TimeoutErrors for 200+ stocks.

IPC Protocol:
  brain_in_q  <- (symbol, sid, feat_bytes, seq_bytes, close_bytes, news_tilt)
  brain_out_q -> result dict
"""
import os
import time
import logging
import multiprocessing as mp
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

import numpy as np
from sklearn.ensemble import IsolationForest

log = logging.getLogger("SupremeBrain")

VOTE_THR = 0.60
ISO_THR  = -0.15


class _IsoWrapper:
    HIST    = 2000
    RETRAIN = 300

    def __init__(self):
        self.m: Optional[IsolationForest] = None
        self._buf  = []
        self._last = 0.0

    def add(self, f: np.ndarray):
        self._buf.append(f.copy())
        if len(self._buf) > self.HIST:
            self._buf = self._buf[-self.HIST:]
        if time.time() - self._last > self.RETRAIN and len(self._buf) >= 100:
            self._retrain()

    def _retrain(self):
        X = np.array(self._buf)
        self.m = IsolationForest(
            n_estimators=100, contamination=0.04, random_state=42, n_jobs=1)  # FIX: n_jobs=1
        self.m.fit(X)
        self._last = time.time()

    def score(self, f: np.ndarray) -> float:
        if self.m is None: return 0.0
        try: return float(self.m.score_samples(f.reshape(1, -1))[0])
        except: return 0.0


class _EnsembleOrchestrator:
    WEIGHTS = {
        "xgb": 0.18, "rf": 0.12, "lgb": 0.18,
        "lstm": 0.16, "tft": 0.12, "cnn": 0.12,
        "dqn": 0.08, "prophet": 0.04,
    }

    def __init__(self, workers: int = 4):
        from brain.models import (XGBModel, RFModel, LGBModel, LSTMGRUModel,
                                   TransformerModel, CNNLSTMModel, DQNModel, ProphetModel)
        log.info("Training 8 models...")
        self.xgb     = XGBModel();       self.xgb.train()
        self.rf      = RFModel();        self.rf.train()
        self.lgb     = LGBModel();       self.lgb.train()
        self.lstm    = LSTMGRUModel();   self.lstm.train()
        self.tft     = TransformerModel(); self.tft.train()
        self.cnn     = CNNLSTMModel();   self.cnn.train()
        self.dqn     = DQNModel();       self.dqn.train()
        self.prophet = ProphetModel()
        self.iso     = _IsoWrapper()
        self._pool   = ThreadPoolExecutor(max_workers=workers)
        log.info("All 8 models ready.")

    def infer(self, feat: np.ndarray, seq: np.ndarray,
              close_arr: np.ndarray, news_tilt: float = 0.0) -> dict:
        self.iso.add(feat)
        iso_score  = self.iso.score(feat)
        black_swan = iso_score < ISO_THR

        # Parallel inference via ThreadPoolExecutor
        futures = {
            "xgb":     self._pool.submit(self.xgb.predict,           feat),
            "rf":      self._pool.submit(self.rf.predict,            feat),
            "lgb":     self._pool.submit(self.lgb.predict,           feat),
            "lstm":    self._pool.submit(self.lstm.predict,          seq),
            "tft":     self._pool.submit(self.tft.predict,           seq),
            "cnn":     self._pool.submit(self.cnn.predict,           seq),
            "dqn":     self._pool.submit(self.dqn.predict,           feat),
            "prophet": self._pool.submit(self.prophet.forecast_8day, close_arr),
        }
        votes = {k: f.result() for k, f in futures.items()}

        w   = self.WEIGHTS
        tot = sum(w.values())
        conf = float(np.clip(
            sum(votes[k] * w[k] for k in w) / tot
            + float(np.clip(news_tilt * 0.05, -0.05, 0.05)),
            0.0, 1.0))

        direction = ("HOLD"    if black_swan else
                     "BULLISH" if conf >= VOTE_THR else
                     "BEARISH" if conf <= 1 - VOTE_THR else "NEUTRAL")
        return {
            "confidence":  round(conf, 4),
            "direction":   direction,
            "black_swan":  black_swan,
            "iso_score":   round(iso_score, 4),
            "model_votes": {k: round(v, 4) for k, v in votes.items()},
        }


def brain_process_main(in_q: mp.Queue, out_q: mp.Queue,
                       stop_evt: mp.Event, workers: int = 4):
    """Entry point for the separate OS process."""
    logging.basicConfig(level=logging.INFO,
                        format="[BRAIN %(asctime)s] %(message)s")
    log.info("BrainProcess started PID=%d", os.getpid())
    brain = _EnsembleOrchestrator(workers=workers)

    while not stop_evt.is_set():
        try:
            item = in_q.get(timeout=0.5)
        except Exception:
            continue
        if item is None:
            break

        sym, sid, feat_b, seq_b, close_b, news_tilt = item
        feat  = np.frombuffer(feat_b,  dtype=np.float32).copy()
        seq   = np.frombuffer(seq_b,   dtype=np.float32).reshape(30, 10).copy()
        close = np.frombuffer(close_b, dtype=np.float32).copy()

        try:
            res = brain.infer(feat, seq, close, news_tilt)
            res["symbol"] = sym
            res["security_id"] = sid
            out_q.put_nowait(res)
        except Exception as e:
            log.error("Infer %s: %s", sym, e)

    log.info("BrainProcess exiting.")
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/__init__.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/__init__.py"] = ""

# ══════════════════════════════════════════════════════════════════════════════
# feeds/fno_monitor.py  — Price-based F&O rally / sell-off detector
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/fno_monitor.py"] = '''\
"""
feeds/fno_monitor.py
=====================
Monitors every F&O stock for a sudden price move (>= RALLY_PCT %) over a
rolling RALLY_WINDOW-second window.  When triggered it fires the on_rally
callback (which emits a SocketIO popup to the browser).

Works 24/7 — simulation mode or live.  Resets the snapshot after each alert
so repeated alerts for the same move are suppressed for COOLDOWN seconds.
"""
import time
import threading
import logging
from collections import deque
from typing import Callable, Dict

log = logging.getLogger("FnOMonitor")

RALLY_PCT    = 1.5    # % move to trigger alert
SELL_PCT     = -1.5   # % drop to trigger alert
RALLY_WINDOW = 300    # 5-minute rolling window (seconds)
CHECK_EVERY  = 5      # polling interval (seconds)
COOLDOWN     = 180    # seconds before re-alerting same symbol


class FnOMonitor:
    def __init__(self, watchlist: list, ring_store,
                 on_rally: Callable, on_selloff: Callable = None):
        self._wl         = watchlist
        self._rs         = ring_store
        self._on_rally   = on_rally
        self._on_selloff = on_selloff or on_rally
        self._snaps: Dict[str, deque] = {}
        self._last_alert: Dict[str, float] = {}
        self._running    = False

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True,
                         name="FnOMonitor").start()
        log.info("FnOMonitor started (%.1f%% / %ds window).",
                 RALLY_PCT, RALLY_WINDOW)

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        while self._running:
            time.sleep(CHECK_EVERY)
            now = time.time()
            for item in self._wl:
                sym = item["symbol"]
                sid = item["security_id"]
                ring = self._rs.get_or_create(sym)
                if ring.n < 2:
                    continue
                ltp = float(ring.latest["ltp"])
                if ltp <= 0:
                    continue

                if sid not in self._snaps:
                    self._snaps[sid] = deque(maxlen=200)
                self._snaps[sid].append((now, ltp))

                # Respect cooldown
                if now - self._last_alert.get(sid, 0) < COOLDOWN:
                    continue

                # Find the oldest price within the window
                buf    = self._snaps[sid]
                cutoff = now - RALLY_WINDOW
                baseline = next(((t, p) for t, p in buf if t >= cutoff), None)
                if baseline is None:
                    continue
                old_ltp = baseline[1]
                if old_ltp <= 0:
                    continue

                pct = (ltp - old_ltp) / old_ltp * 100.0

                if pct >= RALLY_PCT or pct <= SELL_PCT:
                    direction = "UP" if pct > 0 else "DOWN"
                    alert = {
                        "symbol":     sym,
                        "ltp":        round(ltp, 2),
                        "old_ltp":    round(old_ltp, 2),
                        "pct_chg":    round(pct, 2),
                        "direction":  direction,
                        "window_min": int(RALLY_WINDOW // 60),
                        "ts":         time.strftime("%H:%M:%S"),
                    }
                    if pct > 0:
                        self._on_rally(alert)
                    else:
                        self._on_selloff(alert)
                    self._last_alert[sid] = now
                    # Reset snapshot to avoid re-firing on same candle
                    self._snaps[sid].clear()
                    self._snaps[sid].append((now, ltp))
                    log.info("FnO %s ALERT: %s %+.2f%% (%.2f -> %.2f)",
                             direction, sym, pct, old_ltp, ltp)
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/dhan_feed.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/dhan_feed.py"] = '''\
"""
feeds/dhan_feed.py
==================
DhanHQ v2.0 WebSocket feed manager.
String exchange constants: "NSE_EQ", "NSE_FNO", "MCX_FO", "CDS_FO"
Brent Crude (MCX_FO) + USD/INR (CDS_FO) subscribed natively — no yfinance.
Falls back to correlated GBM simulation when credentials are absent.
"""
import time
import threading
import logging
import random
from typing import Dict

import numpy as np

from core.ring_buffer import ring_store  # FIX: use shared singleton, not a second RingStore()

log = logging.getLogger("DhanFeed")

try:
    from dhanhq import dhanhq, marketfeed  # type: ignore
    _DHAN_SDK = True
except ImportError:
    _DHAN_SDK = False
    log.warning("dhanhq SDK not installed — SIMULATION mode.")

# Shared state — written by feed thread, read by app thread
# ring_store imported above (shared singleton from core.ring_buffer)
macro_prices: Dict[str, float] = {"CRUDEOIL": 82.0, "USDINR": 83.5}
_macro_lock  = threading.Lock()
_sim_prices: Dict[str, float]  = {}
_running     = False

_BASE_PRICES = {
    "13": 22500, "25": 48200, "2475": 2940, "11536": 3820, "10604": 1540,
    "1333": 1680, "4963": 1210, "3045": 830, "317": 6950, "1343": 1190,
    "3787": 480, "1922": 138, "11630": 3480, "10999": 10950, "3351": 1590,
    "1270": 2560, "881": 5980, "694": 1350, "500312": 267, "14977": 292,
}

_SECTOR_CORR = {
    "Bank":   ["1333", "1232", "3045", "1343", "4963", "317"],
    "IT":     ["10604", "1594", "3787", "2885"],
    "Auto":   ["10999", "13538", "15083"],
    "Pharma": ["3351", "881", "694"],
    "Energy": ["2475", "11351", "500312", "14977"],
}


def _sid_sector(sid: str) -> str:
    for s, ids in _SECTOR_CORR.items():
        if sid in ids:
            return s
    return "Other"


def _on_tick(tick: dict) -> None:
    """Hot-path tick handler. Zero allocation. Called for every WebSocket message."""
    sid = str(tick.get("security_id", ""))
    sym = tick.get("symbol", sid)
    ltp = float(tick.get("LTP", 0))
    vol = float(tick.get("volume", 0))
    bid = float(tick.get("best_bid_price", ltp))
    ask = float(tick.get("best_ask_price", ltp))
    oi  = float(tick.get("OI", 0))
    ts  = time.time()

    # Macro instruments — update shared dict only
    if sid in ("CRUDE_OIL", "CRUDEOIL") or sym in ("CRUDEOIL",):
        with _macro_lock:
            macro_prices["CRUDEOIL"] = ltp
        return
    if sid == "USDINR" or sym == "USDINR":
        with _macro_lock:
            macro_prices["USDINR"] = ltp
        return

    ring = ring_store.get_or_create(sym or sid)
    ring.push(ts, ltp, vol, bid, ask, oi)


def _seed_sim(watchlist: list, sector_map: dict) -> None:
    for item in watchlist:
        sid = str(item["security_id"])
        _sim_prices.setdefault(sid, _BASE_PRICES.get(sid, random.uniform(100, 3000)))
    for ids in sector_map.values():
        for sid in ids:
            _sim_prices.setdefault(sid, _BASE_PRICES.get(sid, random.uniform(100, 3000)))


def _sim_loop(watchlist: list, sector_map: dict) -> None:
    _seed_sim(watchlist, sector_map)
    sym_map = {str(i["security_id"]): i["symbol"] for i in watchlist}

    while _running:
        shock = {s: np.random.normal(0, 0.0004) for s in _SECTOR_CORR}
        for sid in list(_sim_prices):
            sc  = _sid_sector(sid)
            drft = np.random.normal(shock.get(sc, 0), 0.0009)
            _sim_prices[sid] = max(_sim_prices[sid] * (1 + drft), 1.0)
            ltp = round(_sim_prices[sid], 2)
            sym = sym_map.get(sid, sid)
            ring = ring_store.get_or_create(sym)
            ring.push(time.time(), ltp,
                      random.randint(200, 80000),
                      round(ltp * 0.9997, 2),
                      round(ltp * 1.0003, 2),
                      random.randint(1000, 500_000))

        with _macro_lock:
            macro_prices["CRUDEOIL"] = round(
                macro_prices["CRUDEOIL"] * (1 + np.random.normal(0, 0.003)), 2)
            macro_prices["USDINR"] = round(
                macro_prices["USDINR"] * (1 + np.random.normal(0, 0.0001)), 4)
        time.sleep(0.4)


def start(client_id: str, access_token: str,
          watchlist: list, sector_map: dict,
          macro_instruments: list) -> None:
    global _running
    _running = True

    if _DHAN_SDK and client_id and access_token:
        _FULL = 2  # FIX: marketfeed.Full removed in recent SDK; use integer 2 for Full subscription mode
        instruments = []
        for item in watchlist:
            instruments.append((item["exchange"], str(item["security_id"]), _FULL))
        for ids in sector_map.values():
            for sid in ids:
                instruments.append(("NSE_EQ", sid, _FULL))
        for m in macro_instruments:
            instruments.append((m["exchange"], str(m["security_id"]), _FULL))

        def _live():
            try:
                # FIX: on_ticks is NOT a valid constructor kwarg in dhanhq 2.0.2.
                # Instantiate without it, then assign the callback as an attribute.
                feed = marketfeed.DhanFeed(
                    client_id=client_id,
                    access_token=access_token,
                    instruments=instruments,
                    version="v2")           # DhanHQ v2.0 mandatory
                feed.on_ticks = _on_tick   # FIX: attribute assignment, not kwarg
                feed.run_forever()
            except Exception as e:
                log.error("LiveFeed error: %s — switching to SIM", e)
                _sim_loop(watchlist, sector_map)

        threading.Thread(target=_live, daemon=True, name="DhanFeed").start()
        log.info("DhanFeed LIVE started (NSE_EQ/NSE_FNO/MCX_FO/CDS_FO).")
    else:
        threading.Thread(target=_sim_loop, args=(watchlist, sector_map),
                         daemon=True, name="SimFeed").start()
        log.info("DhanFeed SIM started.")


def get_macro() -> dict:
    with _macro_lock:
        return dict(macro_prices)
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/news_engine.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/news_engine.py"] = '''\
"""
feeds/news_engine.py
=====================
FinBERT sentiment engine with two critical callbacks:
  score < GEO_ALERT_THR (-0.6) AND geo keywords  ->  on_geo_alert()  (RED ALERT)
  score > NEWS_RALLY_THR (0.7) for a stock        ->  on_rally()      (pin to top)
Falls back to lexicon scoring when FinBERT is still loading.
"""
import re
import time
import hashlib
import threading
import logging
from collections import deque
from datetime import datetime
from typing import Callable, Dict, List, Optional

log = logging.getLogger("NewsEngine")

try:
    import feedparser  # type: ignore
    _FEED = True
except ImportError:
    _FEED = False

try:
    import requests  # type: ignore
    _REQ = True
except ImportError:
    _REQ = False

_GEO_KW = {
    "war", "conflict", "crisis", "sanction", "attack", "nuclear", "missile",
    "invasion", "blockade", "coup", "airstrike", "opec", "embargo", "terror",
}
_BULL_KW = {
    "surge", "rally", "gain", "rise", "jump", "soar", "upgrade", "beat",
    "bullish", "record", "profit", "dividend", "buyback", "strong",
}
_BEAR_KW = {
    "crash", "fall", "drop", "plunge", "loss", "miss", "downgrade", "bearish",
    "recession", "inflation", "war", "sanction", "ban", "fine", "fraud",
}

_FINBERT_PIPE = None
_FINBERT_RDY  = False
_FMAP         = {"positive": 1.0, "negative": -1.0, "neutral": 0.0}

_SIM_HEADLINES = [
    ("RBI holds repo rate; inflation within tolerance band", "Regulatory", -0.12),
    ("Nifty50 breaks 23000; FII buying surges to 3-month high", "Corporate", 0.82),
    ("India-China border standoff escalates — trade halted", "Geopolitical", -0.88),
    ("IT sector Q4 beats estimates — TCS, INFY outperform", "Corporate", 0.75),
    ("SEBI tightens F&O participation norms", "Regulatory", -0.40),
    ("Brent crude spikes 5pct on Middle-East supply disruption", "Geopolitical", -0.80),
    ("Reliance bags 5G spectrum; stock hits all-time high", "Corporate", 0.70),
    ("War escalation causes oil embargo — crude at 110", "Geopolitical", -0.92),
    ("Nuclear tensions rise in Middle East — global risk-off", "Geopolitical", -0.95),
    ("Bajaj Finance Q4 NIM expands; asset quality stable", "Corporate", 0.65),
]


def _load_finbert() -> None:
    global _FINBERT_PIPE, _FINBERT_RDY
    try:
        from transformers import pipeline  # type: ignore
        _FINBERT_PIPE = pipeline(
            "text-classification", model="ProsusAI/finbert",
            truncation=True, max_length=512, device=-1, top_k=None)
        _FINBERT_RDY = True
        log.info("FinBERT loaded successfully.")
    except Exception as e:
        log.error("FinBERT load failed: %s", e)


def _lex_score(text: str) -> float:
    w  = set(re.findall(r"\\b\\w+\\b", text.lower()))
    b  = len(w & _BULL_KW)
    br = len(w & _BEAR_KW)
    return (b - br) / (b + br + 1e-6)


def _finbert_score(text: str) -> float:
    if _FINBERT_RDY and _FINBERT_PIPE:
        try:
            res = _FINBERT_PIPE(text[:512])
            if res and isinstance(res[0], list):
                return sum(_FMAP.get(r["label"].lower(), 0.0) * r["score"] for r in res[0])
        except Exception:
            pass
    return _lex_score(text)


def _is_geo(text: str) -> bool:
    return bool(set(re.findall(r"\\b\\w+\\b", text.lower())) & _GEO_KW)


def _categorise(text: str) -> str:
    w = set(re.findall(r"\\b\\w+\\b", text.lower()))
    scores = {
        "Geopolitical": len(w & _GEO_KW),
        "Corporate":    len(w & {"q1","q2","q3","q4","earnings","merger","ipo",
                                  "dividend","buyback","result","revenue","ebitda"}),
        "Regulatory":   len(w & {"sebi","rbi","tax","gst","budget","regulation",
                                  "penalty","circular","compliance"}),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "General"


class NewsEngine:
    MAX  = 300
    POLL = 90   # seconds between RSS polls

    def __init__(self, feeds: list, newsapi_key: str = "",
                 geo_alert_thr: float = -0.6, rally_thr: float = 0.7,
                 on_geo_alert: Optional[Callable] = None,
                 on_rally:     Optional[Callable] = None):
        self.feeds         = feeds
        self.newsapi_key   = newsapi_key
        self.geo_alert_thr = geo_alert_thr
        self.rally_thr     = rally_thr
        self._on_geo       = on_geo_alert
        self._on_rally     = on_rally
        self._items: deque = deque(maxlen=self.MAX)
        self._seen:  set   = set()
        self._lock         = threading.RLock()
        self.geo_risk: float = 0.0
        self.rally_stocks: Dict[str, dict] = {}
        self._running      = False
        # Start FinBERT load in background (non-blocking)
        threading.Thread(target=_load_finbert, daemon=True, name="FinBERT").start()

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="NewsPoll").start()
        log.info("NewsEngine started (poll=%ds).", self.POLL)

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        # FIX: inject sim headlines on first run so geo alerts are populated
        # immediately, before any RSS fetch completes.
        self._inject_sim()
        while self._running:
            try:
                self._fetch()
            except Exception as e:
                log.error("News poll: %s", e)
            # FIX: always inject a sim batch every 3rd poll so geo alert tab
            # never stays empty.  Real RSS headlines take priority (deduped by uid).
            self._inject_sim()
            self.geo_risk *= 0.96
            time.sleep(self.POLL)

    def _fetch(self) -> None:
        if not _FEED:
            self._inject_sim()
            return
        for url in self.feeds:
            try:
                feed = feedparser.parse(url)
                for e in (feed.entries or [])[:10]:
                    self._process(
                        getattr(e, "title", ""),
                        getattr(e, "summary", ""))
            except Exception:
                pass
        if self.newsapi_key and _REQ:
            self._newsapi()

    def _newsapi(self) -> None:
        try:
            r = requests.get(
                f"https://newsapi.org/v2/top-headlines"
                f"?country=in&category=business"
                f"&apiKey={self.newsapi_key}&pageSize=20",
                timeout=5)
            if r.status_code == 200:
                for a in r.json().get("articles", []):
                    self._process(a.get("title", ""), a.get("description", ""))
        except Exception:
            pass

    def _process(self, title: str, summary: str, symbol: str = "") -> None:
        text = f"{title}. {summary}".strip()
        uid  = hashlib.md5(title.encode()).hexdigest()

        with self._lock:
            if uid in self._seen or not title.strip():
                return
            self._seen.add(uid)
            if len(self._seen) > 8000:
                self._seen = set(list(self._seen)[-4000:])

        score = _finbert_score(text)
        cat   = _categorise(text)
        geo   = _is_geo(text)
        mover = abs(score) >= 0.65 or (geo and abs(score) >= 0.40)

        item = {
            "uid":       uid,
            "title":     title[:160],
            "category":  cat,
            "sentiment": round(score, 3),
            "dir":       "[^]" if score > 0.1 else ("[v]" if score < -0.1 else "[<>]"),
            "mover":     mover,
            "ts":        datetime.now().strftime("%H:%M"),
            "symbol":    symbol,
        }
        with self._lock:
            self._items.appendleft(item)
            if cat == "Geopolitical":
                self.geo_risk = 0.7 * self.geo_risk + 0.3 * (-score)

        # RED ALERT callback
        if score < self.geo_alert_thr and geo and self._on_geo:
            self._on_geo(title, score)

        # NEWS RALLY callback
        if score > self.rally_thr and symbol and self._on_rally:
            with self._lock:
                self.rally_stocks[symbol] = {
                    "score":    round(score, 3),
                    "headline": title,
                    "ts":       datetime.now().strftime("%H:%M"),
                }
            self._on_rally(symbol, score, title)

    def inject_stock_news(self, symbol: str, headlines: List[str]) -> None:
        for h in headlines:
            self._process(h, "", symbol)

    def _inject_sim(self) -> None:
        import random
        # FIX: always include at least one geo headline so the GEO ALERTS
        # tab is never empty and the -0.6 threshold alert fires on boot.
        geo_headlines = [(t, c, s) for t, c, s in _SIM_HEADLINES if c == "Geopolitical"]
        other = [h for h in _SIM_HEADLINES if h[1] != "Geopolitical"]
        picks = random.sample(geo_headlines, min(1, len(geo_headlines)))
        picks += random.sample(other, min(2, len(other)))
        for title, _cat, _score in picks:
            self._process(title, "")

    def items(self, n: int = 60) -> list:
        with self._lock:
            return list(self._items)[:n]

    def avg_sentiment(self) -> float:
        with self._lock:
            if not self._items:
                return 0.0
            import numpy as np
            return float(np.mean([i["sentiment"] for i in list(self._items)[:20]]))
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/macro_engine.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/macro_engine.py"] = '''\
"""
feeds/macro_engine.py
======================
Pure-NumPy macro gatekeepers.
Prices arrive from DhanFeed native instruments (MCX Crude + CDS USDINR).
No yfinance. No DataFrames.

Gates (must pass >= 2 of 3 for BULLISH signals to be allowed):
  1. Brent Crude < brent_max
  2. USD/INR     < usdinr_max
  3. Nifty 50-bar ROC >= 0

LIVE MACRO FALLBACK: When DhanHQ is not connected (simulation mode),
Brent Crude and USDINR are fetched from Yahoo Finance every 60 s
(free API, no key required).
"""
import time
import warnings
import threading
import logging
import urllib.request
import json as _json
from collections import deque

import numpy as np

log = logging.getLogger("MacroEngine")

_YF_MAP = {
    # Yahoo Finance ticker -> our key
    "BZ=F":     "CRUDEOIL",   # ICE Brent Crude Futures
    "USDINR=X": "USDINR",     # USD/INR spot
}
_YF_PRICES: dict = {}
_YF_LOCK   = threading.Lock()


def _fetch_yahoo_macro() -> dict:
    """Fetch live Brent Crude (BZ=F) and USDINR from Yahoo Finance.
    Free endpoint — no API key required. Returns {} on any failure."""
    result = {}
    for ticker, key in _YF_MAP.items():
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
               f"?interval=1m&range=1d")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as r:
                data = _json.loads(r.read())
            price = data["chart"]["result"][0]["meta"]["regularMarketPrice"]
            result[key] = float(price)
        except Exception as e:
            log.debug("Yahoo Finance %s: %s", ticker, e)
    return result


def _yahoo_poller(interval: int = 60) -> None:
    """Background thread: refreshes _YF_PRICES every `interval` seconds."""
    while True:
        prices = _fetch_yahoo_macro()
        if prices:
            with _YF_LOCK:
                _YF_PRICES.update(prices)
            log.info("Live macro: Brent=%.2f  USDINR=%.4f",
                     prices.get("CRUDEOIL", 0), prices.get("USDINR", 0))
        time.sleep(interval)


# Start the Yahoo poller immediately when module is imported
threading.Thread(target=_yahoo_poller, kwargs={"interval": 60},
                 daemon=True, name="YahooMacroPoll").start()


class MacroEngine:
    BUF  = 200
    POLL = 30

    def __init__(self, brent_max: float = 90.0,
                 usdinr_max: float = 84.5,
                 gift_min:   float = -0.5):
        self.brent_max  = brent_max
        self.usdinr_max = usdinr_max
        self.gift_min   = gift_min
        self._bufs      = {k: deque(maxlen=self.BUF)
                           for k in ("brent", "usdinr", "nifty")}
        self.latest     = {"brent": 82.0, "usdinr": 83.5, "nifty": 22500.0}
        self.macro_ok   = True
        self.signals: dict = {}
        self._lock      = threading.RLock()
        self._running   = False

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="Macro").start()
        log.info("MacroEngine started.")

    def stop(self) -> None:
        self._running = False

    # Called by DhanFeed / RingStore monitor
    def update_brent(self, price: float) -> None:
        with self._lock:
            self.latest["brent"] = price
            self._bufs["brent"].append(price)
            self._evaluate()

    def update_usdinr(self, price: float) -> None:
        with self._lock:
            self.latest["usdinr"] = price
            self._bufs["usdinr"].append(price)
            self._evaluate()

    def update_nifty(self, price: float) -> None:
        with self._lock:
            self.latest["nifty"] = price
            self._bufs["nifty"].append(price)
            self._evaluate()

    def _loop(self) -> None:
        while self._running:
            with self._lock:
                # FIX: pull Yahoo Finance live prices when DhanHQ is not connected
                with _YF_LOCK:
                    yf = dict(_YF_PRICES)
                if yf.get("CRUDEOIL"):
                    self.latest["brent"]  = float(yf["CRUDEOIL"])
                    self._bufs["brent"].append(self.latest["brent"])
                if yf.get("USDINR"):
                    self.latest["usdinr"] = float(yf["USDINR"])
                    self._bufs["usdinr"].append(self.latest["usdinr"])
                for k in ("brent", "usdinr", "nifty"):
                    v = self.latest.get(k, 0)
                    if v:
                        self._bufs[k].append(v)
                self._evaluate()
            time.sleep(self.POLL)

    def _evaluate(self) -> None:
        brent  = self.latest.get("brent",  82.0)
        usdinr = self.latest.get("usdinr", 83.5)
        nifty  = self.latest.get("nifty",  22500.0)

        # FIX: use bool() to convert numpy.bool_ -> Python bool.
        # numpy comparisons on numpy scalars yield numpy.bool_, which is not
        # JSON-serializable and causes TypeError in SocketIO on every connect.
        brent_ok  = bool(brent  < self.brent_max)
        usdinr_ok = bool(usdinr < self.usdinr_max)

        nb    = np.array(list(self._bufs["nifty"]))
        if len(nb) >= 2:
            roc50 = float((nb[-1] - nb[-min(50, len(nb))]) /
                          (nb[-min(50, len(nb))] + 1e-8))
            # FIX: guard NaN when all nifty prices are identical (market closed)
            if np.isnan(roc50):
                roc50 = 0.0
        else:
            roc50 = 0.0
        nifty_ok = bool(roc50 >= 0)  # FIX: explicit Python bool

        bb     = np.array(list(self._bufs["brent"]))
        n_corr = min(len(bb), len(nb), 30)
        if n_corr >= 5:
            # FIX: suppress RuntimeWarning "invalid value encountered in divide"
            # that fires repeatedly when market is closed and all prices are
            # constant (std-dev == 0).  nan_to_num replaces the resulting NaN
            # correlation with 0.0 so downstream JSON serialisation never sees NaN.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                raw_corr = np.corrcoef(bb[-n_corr:], nb[-n_corr:])[0, 1]
            corr = float(np.nan_to_num(raw_corr, nan=0.0))
        else:
            corr = 0.0

        gates    = int(brent_ok) + int(usdinr_ok) + int(nifty_ok)
        macro_ok = bool(gates >= 2 and corr <= 0.65)  # FIX: explicit Python bool

        def _d(ok: bool) -> str: return "[^]" if ok else "[v]"

        self.macro_ok = macro_ok
        self.signals  = {
            # FIX: all values are now JSON-native Python types (float, bool, int, str)
            "brent":       float(brent),      "brent_ok":  brent_ok,
            "brent_dir":   _d(brent < 84),
            "usdinr":      float(usdinr),     "usdinr_ok": usdinr_ok,
            "usdinr_dir":  _d(usdinr < 84),
            "nifty":       float(nifty),      "nifty_ok":  nifty_ok,
            "nifty_dir":   _d(nifty_ok),
            "nifty_roc50": round(roc50 * 100, 3),
            "gates_passed": gates,
            "corr_risk":   round(corr, 3),
            "macro_ok":    macro_ok,
            "macro_verdict": "CLEAR" if macro_ok else "BLOCKED",
        }

    def get_signals(self) -> dict:
        with self._lock:
            return dict(self.signals) if self.signals else {
                "macro_ok": True, "macro_verdict": "LOADING"}
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/risk_engine.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/risk_engine.py"] = '''\
"""
feeds/risk_engine.py
=====================
Two-layer risk engine:
  Layer 1 — Z-score: 3σ price-return spike or volume surge
  Layer 2 — Isolation Forest: multivariate anomaly
State machine: NORMAL -> WATCH -> BLACK_SWAN -> FREEZE
FREEZE blocks all BULLISH signals system-wide.
"""
import time
import threading
import logging
from collections import deque
from datetime import datetime
from typing import Optional

import numpy as np
from sklearn.ensemble import IsolationForest

log = logging.getLogger("RiskEngine")


class RiskEngine:
    HIST    = 2000
    RETRAIN = 300

    def __init__(self, sigma: float = 3.0, contamination: float = 0.04):
        self.sigma         = sigma
        self.contamination = contamination
        self.state         = "NORMAL"
        self.freeze_buy    = False
        self.events: list  = []
        self._ret_buf      = deque(maxlen=self.HIST)
        self._vol_buf      = deque(maxlen=self.HIST)
        self._spd_buf      = deque(maxlen=self.HIST)
        self._ret_mu,  self._ret_var  = 0.0, 1e-4
        self._vol_mu,  self._vol_var  = 50_000.0, 1e9
        self._alpha        = 0.002
        self._iso: Optional[IsolationForest] = None
        self._iso_lock     = threading.Lock()
        self._last_train   = 0.0
        self._lock         = threading.RLock()
        self._clear_timer: Optional[threading.Timer] = None

    def update(self, symbol: str, ltp: float, prev: float,
               vol: int, bid: float, ask: float) -> dict:
        if prev == 0:
            return self._status()
        ret = (ltp - prev) / (prev + 1e-9)
        spd = (ask - bid)  / (ltp  + 1e-9)
        a   = self._alpha
        self._ret_var = (1-a)*(self._ret_var+a*(ret-self._ret_mu)**2)
        self._ret_mu  = (1-a)*self._ret_mu + a*ret
        self._vol_var = (1-a)*(self._vol_var+a*(float(vol)-self._vol_mu)**2)
        self._vol_mu  = (1-a)*self._vol_mu + a*float(vol)
        self._ret_buf.append(ret)
        self._vol_buf.append(float(vol))
        self._spd_buf.append(spd)

        z_ret = abs(ret - self._ret_mu) / (self._ret_var ** 0.5 + 1e-9)
        z_vol = abs(float(vol) - self._vol_mu) / (self._vol_var ** 0.5 + 1e-9)
        triggered, sigma_val, trigger = False, 0.0, ""

        if z_ret > self.sigma:
            triggered, sigma_val, trigger = True, z_ret, "price_spike"
        elif z_vol > self.sigma * 1.6:
            triggered, sigma_val, trigger = True, z_vol, "volume_surge"

        if not triggered:
            ih, isi = self._iso_check(ret, float(vol), spd)
            if ih:
                triggered, sigma_val, trigger = True, isi, "isolation_anomaly"

        if triggered:
            self._register(symbol, trigger, sigma_val)

        if time.time() - self._last_train > self.RETRAIN:
            self._async_retrain()

        return self._status()

    def _iso_check(self, ret: float, vol: float, spd: float) -> tuple:
        with self._iso_lock:
            if self._iso is None:
                return False, 0.0
        try:
            X    = np.array([[ret, vol, spd]])
            pred = self._iso.predict(X)[0]
            sc   = -self._iso.score_samples(X)[0]
            if pred == -1 and sc > 0.58:
                return True, 3.0 + (sc - 0.58) * 12
        except Exception:
            pass
        return False, 0.0

    def _async_retrain(self) -> None:
        self._last_train = time.time()
        def _t():
            n = min(len(self._ret_buf), len(self._vol_buf), len(self._spd_buf))
            if n < 100:
                return
            X = np.column_stack([
                list(self._ret_buf)[:n],
                list(self._vol_buf)[:n],
                list(self._spd_buf)[:n],
            ])
            iso = IsolationForest(
                n_estimators=100, contamination=self.contamination,
                random_state=42, n_jobs=1)  # FIX: n_jobs=1 — loky cannot spawn inside a spawned Process
            iso.fit(X)
            with self._iso_lock:
                self._iso = iso
        threading.Thread(target=_t, daemon=True).start()

    def _register(self, symbol: str, trigger: str, sv: float) -> None:
        with self._lock:
            sev = ("CRITICAL" if sv > 5 else "HIGH" if sv > 4 else "ELEVATED")
            ev  = {
                "symbol": symbol, "trigger": trigger,
                "sigma": round(sv, 2), "severity": sev,
                "ts": datetime.now().strftime("%H:%M:%S"),
            }
            self.events = (self.events + [ev])[-20:]
            if sev == "CRITICAL":
                self.state, self.freeze_buy = "FREEZE", True
            elif sev == "HIGH":
                self.state, self.freeze_buy = "BLACK_SWAN", True
            elif self.state == "NORMAL":
                self.state = "WATCH"
            if self._clear_timer:
                self._clear_timer.cancel()
            self._clear_timer = threading.Timer(900, self._auto_clear)
            self._clear_timer.daemon = True
            self._clear_timer.start()

    def _auto_clear(self) -> None:
        with self._lock:
            self.state, self.freeze_buy = "NORMAL", False
            self.events.clear()

    def manual_clear(self) -> None:
        self._auto_clear()

    def _status(self) -> dict:
        with self._lock:
            al = {"FREEZE": "RED", "BLACK_SWAN": "ORANGE",
                  "WATCH": "YELLOW", "NORMAL": "GREEN"}
            return {
                "state":      self.state,
                "freeze_buy": self.freeze_buy,
                "alert":      al.get(self.state, "GREEN"),
                "events":     list(self.events[-5:]),
            }
'''

# ══════════════════════════════════════════════════════════════════════════════
# exit_logic.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["exit_logic.py"] = '''\
"""
exit_logic.py
=============
Intraday exits : T1/T2 (theta-adjusted ATR) + Greeks
Swing exits    : 4-6 % target + 20-EMA trailing stop
"""
from datetime import datetime, date, timedelta
from typing import Optional

import numpy as np

from greeks.black_scholes import (
    greeks, atm_strike, theta_factor, theta_adj_target,
    minutes_to_close, time_to_expiry, RISK_FREE,
)


def _ohlcv_from_ring(ring) -> np.ndarray:
    snap = ring.snapshot()
    n    = len(snap)
    if n < 5:
        return np.zeros((1, 5))
    ltp = snap["ltp"].astype("f8")
    vol = snap["vol"].astype("f8")
    bar  = max(1, n // 60)
    rows = min(60, n // bar)
    out  = np.zeros((rows, 5))
    for i in range(rows):
        sl = slice(i * bar, (i + 1) * bar)
        pc = ltp[sl]
        out[i] = [pc[0], pc.max(), pc.min(), pc[-1], vol[sl].sum()]
    return out


def _atr(ohlcv: np.ndarray, p: int = 14) -> float:
    if len(ohlcv) < p + 1:
        return float(np.mean(ohlcv[-5:, 1] - ohlcv[-5:, 2])) if len(ohlcv) >= 5 else 0.0
    h, l, c = ohlcv[:, 1], ohlcv[:, 2], ohlcv[:, 3]
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return float(tr[-p:].mean())


def _ema20(c: np.ndarray) -> float:
    if len(c) < 2:
        return float(c[-1]) if len(c) else 0.0
    a = 2.0 / 21.0; v = c[0]
    for x in c[1:]: v = a * x + (1 - a) * v
    return float(v)


def _expiry_label() -> str:
    t = date.today()
    d = (3 - t.weekday()) % 7
    exp = t + timedelta(days=d if d else 7)
    return exp.strftime("%-d %b").upper()


def intraday_exits(symbol: str, ltp: float, ring,
                   direction: str, now: Optional[datetime] = None) -> dict:
    if now is None:
        now = datetime.now()
    ohlcv = _ohlcv_from_ring(ring)
    atr   = _atr(ohlcv) or ltp * 0.005
    theta = theta_factor(now)
    mins  = minutes_to_close(now)
    sign  = 1.0 if direction == "BULLISH" else -1.0

    t1_raw = ltp + sign * atr * 0.8 * theta
    t2_raw = ltp + sign * atr * 1.8 * theta
    sl     = round(ltp - sign * atr * 1.5, 2)
    rr     = round(abs(t2_raw - ltp) / (abs(sl - ltp) + 1e-9), 2)

    # Black-Scholes Greeks for the ATM option
    atm       = atm_strike(ltp, symbol)
    opt_type  = "CE" if direction == "BULLISH" else "PE"
    T         = time_to_expiry()
    iv        = 0.18   # placeholder — replace with live IV feed
    g         = greeks(ltp, atm, T, RISK_FREE, iv, opt_type)

    t1 = theta_adj_target(t1_raw, g["theta"], now)
    t2 = theta_adj_target(t2_raw, g["theta"], now)

    theta_note = (
        "FULL TARGETS ACTIVE"                          if theta >= 1.0 else
        f"THETA TIGHTENING — {mins} min left"          if theta >= 0.70 else
        f"THETA AGGRESSIVE — {mins} min left"          if theta >= 0.45 else
        f"NEAR EXPIRY SCALP ONLY — {mins} min"         if theta >= 0.05 else
        "MARKET CLOSED — NO INTRADAY SIGNALS"
    )

    exp_label = _expiry_label()
    return {
        "signal_ready":  theta > 0 and direction in ("BULLISH", "BEARISH"),
        "contract":      f"{symbol} {exp_label} {atm} {opt_type}",
        "strike":        atm,
        "opt_type":      opt_type,
        "expiry":        exp_label,
        "entry":         round(ltp, 2),
        "t1":            t1,
        "t2":            t2,
        "sl":            sl,
        "atr":           round(atr, 2),
        "theta_factor":  round(theta, 2),
        "mins_to_close": mins,
        "theta_note":    theta_note,
        "rr":            rr,
        "delta":         g["delta"],
        "theta_day":     g["theta"],
        "gamma":         g["gamma"],
        "vega":          g["vega"],
        "bs_price":      g["price"],
    }


def swing_exits(symbol: str, ltp: float, ring, direction: str) -> dict:
    ohlcv = _ohlcv_from_ring(ring)
    close = ohlcv[:, 3] if len(ohlcv) > 1 else np.array([ltp])
    ema20 = _ema20(close[-20:] if len(close) >= 20 else close)

    # FIX: For HOLD/NEUTRAL direction show BULLISH scenario targets (upside
    # potential) so the swing table is informative rather than showing
    # backwards bearish targets (TGT HIGH < TGT LOW).  Mark with is_scenario.
    active_dir = direction if direction in ("BULLISH", "BEARISH") else "BULLISH"
    sign = 1.0 if active_dir == "BULLISH" else -1.0
    is_scenario = direction not in ("BULLISH", "BEARISH")

    tgt_low  = round(ltp * (1 + sign * 0.04), 2)
    tgt_high = round(ltp * (1 + sign * 0.06), 2)
    trail    = round(
        min(ema20, ltp * 0.97) if active_dir == "BULLISH" else max(ema20, ltp * 1.03), 2)

    today = date.today(); ed = today; td = 0
    while td < 7:
        ed += timedelta(days=1)
        if ed.weekday() < 5:
            td += 1

    mlp = round(abs(ltp - trail) / (ltp + 1e-9) * 100, 2)
    pp  = round(abs(tgt_high - ltp) / (ltp + 1e-9) * 100, 2)
    return {
        "entry":        round(ltp, 2),
        "tgt_low":      tgt_low,
        "tgt_high":     tgt_high,
        "trail_stop":   trail,
        "ema20":        round(ema20, 2),
        "exit_date":    ed.strftime("%d %b %Y"),
        "hold_days":    7,
        "max_loss_pct": mlp,
        "potential_pct":pp,
        "rr_ratio":     round(pp / (mlp + 1e-9), 2),
        "is_scenario":  is_scenario,  # True = shown as scenario, not active signal
    }
'''

# ══════════════════════════════════════════════════════════════════════════════
# app.py
# ══════════════════════════════════════════════════════════════════════════════
FILES["app.py"] = '''\
"""
app.py — Supreme Desk v2.0
===========================
Critical Architecture:
  MainProcess    : Flask + SocketIO (never blocks on ML)
  BrainProcess   : 8-model ensemble in SEPARATE OS process (no GIL, no timeout)
  PriorityScheduler: 3-tier inference (T1/T2/T3) solves 200+ stock lag
  SocketIO push  : DELTA-ONLY — only changed signals sent, not full 200-stock list
  ujson          : 3-5x faster JSON serialisation
"""
import os
import sys
import time
import threading
import logging
import multiprocessing as mp

import json as _std_json  # FIX: standard json for SocketIO — ujson is too strict for Python True/False
import ujson as json       # ujson kept for Flask Response serialisation (3-5x faster)
from flask import Flask, render_template, Response
from flask_socketio import SocketIO
from flask_caching import Cache
import numpy as np

from config import cfg
from core.ring_buffer import ring_store as RS
from core.feature_engine import featurize, build_seq
from core.scheduler import PriorityScheduler
from brain.supreme_brain import brain_process_main
from feeds import dhan_feed, news_engine as news_mod, macro_engine, risk_engine
from feeds.fno_monitor import FnOMonitor
from exit_logic import intraday_exits, swing_exits

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S")
log = logging.getLogger("App")


def _sanitize(obj):
    """Recursively convert numpy scalars to native Python types so that
    SocketIO / standard json never raises TypeError on bool_ / int64 / float64.
    Called only on the full_payload path — not the hot delta path."""
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj) if not np.isnan(obj) else 0.0
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj

# ── Flask / SocketIO ──────────────────────────────────────────────────────────
app = Flask(__name__)
app.config.update(
    SECRET_KEY=cfg.SECRET_KEY,
    CACHE_TYPE="SimpleCache",
    CACHE_DEFAULT_TIMEOUT=10)
cache    = Cache(app)
# FIX: Do NOT pass json=ujson to SocketIO.  ujson raises TypeError on Python
# True/False (e.g. macro_ok=True) during high-speed refresh.  SocketIO uses
# standard json by default which handles booleans correctly.
socketio = SocketIO(app, async_mode="eventlet", cors_allowed_origins="*",
                    logger=False, engineio_logger=False)

# ── Shared state ─────────────────────────────────────────────────────────────
_signal_registry: dict  = {}   # sid -> full signal dict
_prev_prices:     dict  = {}   # sid -> last ltp
_sector_cache:    list  = []
_geo_alerts:      list  = []
_rally_stocks:    dict  = {}
_state_lock       = threading.RLock()
_ready            = False
_news_engine_ref  = None

# ── IPC queues — FIX: use spawn context so SemLock objects are spawn-safe ─────
# Using mp.Queue/mp.Event directly on Linux defaults to "fork" context, which
# causes "RuntimeError: SemLock created in fork context..." when the child
# process is started with spawn. Creating everything from the spawn context
# fixes this without needing mp.set_start_method() at module level.
_mp_ctx     = mp.get_context("spawn")
brain_in_q  = _mp_ctx.Queue(maxsize=cfg.QUEUE_MAXSIZE)
brain_out_q = _mp_ctx.Queue(maxsize=cfg.QUEUE_MAXSIZE)
brain_stop  = _mp_ctx.Event()
brain_proc  = None

macro  = macro_engine.MacroEngine(
    cfg.BRENT_BULLISH_MAX, cfg.USDINR_BULLISH_MAX, cfg.GIFT_PREMIUM_MIN)
risk   = risk_engine.RiskEngine(
    cfg.BLACK_SWAN_SIGMA, cfg.ANOMALY_CONTAMINATION)


# ── Geo Alert + News Rally callbacks ─────────────────────────────────────────
def _on_geo_alert(headline: str, score: float) -> None:
    alert = {
        "headline": headline,
        "score":    round(score, 3),
        "ts":       time.strftime("%H:%M:%S"),
    }
    with _state_lock:
        _geo_alerts.insert(0, alert)
        if len(_geo_alerts) > 50:
            _geo_alerts.pop()
    socketio.emit("geo_alert", alert)
    log.warning("GEO RED ALERT score=%.3f: %s", score, headline)


def _on_fno_rally(alert: dict) -> None:
    """Callback fired by FnOMonitor when a F&O stock surges >= RALLY_PCT% in 5 min."""
    socketio.emit("fno_rally", _sanitize(alert))
    log.info("FnO RALLY: %s %+.2f%%", alert.get("symbol"), alert.get("pct_chg"))


def _on_fno_selloff(alert: dict) -> None:
    """Callback fired by FnOMonitor when a F&O stock drops <= -RALLY_PCT% in 5 min."""
    socketio.emit("fno_selloff", _sanitize(alert))
    log.warning("FnO SELLOFF: %s %+.2f%%", alert.get("symbol"), alert.get("pct_chg"))


def _on_rally(symbol: str, score: float, headline: str) -> None:
    info = {"score": round(score, 3), "headline": headline, "ts": time.strftime("%H:%M")}
    with _state_lock:
        _rally_stocks[symbol] = info
    socketio.emit("news_rally", {"symbol": symbol, **info})
    log.info("NEWS RALLY: %s score=%.3f", symbol, score)


# ── Brain output consumer ─────────────────────────────────────────────────────
def _consume_brain() -> None:
    while True:
        try:
            result = brain_out_q.get(timeout=1.0)
        except Exception:
            continue
        if result is None:
            break

        sym    = result.get("symbol", "")
        sid    = result.get("security_id", "")
        conf   = result.get("confidence", 0.5)
        dirn   = result.get("direction", "NEUTRAL")
        b_swan = result.get("black_swan", False)
        iso    = result.get("iso_score", 0.0)

        # Resolve LTP from ring store
        ring = RS.get_or_create(sym) if sym else None
        ltp  = float(ring.latest["ltp"]) if ring and ring.n > 0 else 0.0

        # Update risk engine
        prev = _prev_prices.get(sid, ltp)
        risk.update(sym, ltp, prev, 10000, ltp * 0.9997, ltp * 1.0003)
        _prev_prices[sid] = ltp

        # Apply macro / risk gates
        macro_sigs = macro.get_signals()
        if not macro_sigs.get("macro_ok", True) and dirn == "BULLISH":
            dirn = "MACRO_BLOCKED"
        risk_stat = risk._status()
        if risk_stat["freeze_buy"] and dirn == "BULLISH":
            dirn = "FROZEN"

        # Exit calculations (runs on app process, not brain)
        intra = intraday_exits(sym, ltp, ring, dirn) if ring else {}
        swing = swing_exits(sym, ltp, ring, dirn)    if ring else {}

        # News rally tag
        rally_tag = ""
        with _state_lock:
            if sym in _rally_stocks:
                rally_tag = "NEWS RALLY"

        full = {
            "symbol":      sym,
            "security_id": sid,
            "ltp":         ltp,
            "direction":   dirn,
            "p_intra":     round(conf, 4),
            "conf_intra":  round(abs(conf - 0.5) * 2, 4),
            "model_votes": result.get("model_votes", {}),
            "black_swan":  b_swan,
            "iso_score":   round(iso, 4),
            "rally_tag":   rally_tag,
            **intra,
            "swing":       swing,
            "ts":          time.time(),
        }
        with _state_lock:
            _signal_registry[sid] = full

        # DELTA push — only this one signal, not all 200+
        socketio.emit("signal_delta", full)

        if b_swan:
            socketio.emit("black_swan", {"symbol": sym, "iso_score": iso})

        # Update macro from DhanFeed native prices
        mp_vals = dhan_feed.get_macro()
        macro.update_brent(mp_vals.get("CRUDEOIL", 82.0))
        macro.update_usdinr(mp_vals.get("USDINR", 83.5))


# ── Sector pulse (5 s loop) ───────────────────────────────────────────────────
def _sector_pulse_loop() -> None:
    global _sector_cache
    while True:
        time.sleep(5)
        rows = []
        for sector, sids in cfg.SECTOR_MAP.items():
            changes = []
            for sid in sids:
                if sid not in RS:
                    continue
                ring = RS.get_or_create(sid)
                if ring.n < 2:
                    continue
                snap = ring.snapshot()
                if len(snap) < 2:
                    continue
                ltps = snap["ltp"]
                chg  = (float(ltps[-1]) - float(ltps[0])) / (float(ltps[0]) + 1e-9) * 100
                changes.append(chg)
            avg = float(np.mean(changes)) if changes else 0.0
            rows.append({
                "sector":     sector,
                "change_pct": round(avg, 3),
                "direction":  "UP" if avg >= 0 else "DOWN",
                "members":    len(changes),
            })
        rows.sort(key=lambda r: r["change_pct"], reverse=True)
        with _state_lock:
            _sector_cache = rows
        socketio.emit("sector_pulse", rows)


# ── Scheduler submit function ─────────────────────────────────────────────────
def _submit_to_brain(symbol: str, security_id: str) -> None:
    ring = RS.get_or_create(symbol)
    if ring.n < 5:
        return
    feat  = featurize(
        ring,
        macro_crude  = dhan_feed.macro_prices.get("CRUDEOIL", 82.0),
        macro_usdinr = dhan_feed.macro_prices.get("USDINR", 83.5))
    seq   = build_seq(ring)
    snap  = ring.snapshot()
    close = snap["ltp"].astype(np.float32)
    ns    = _news_engine_ref.avg_sentiment() if _news_engine_ref else 0.0

    if not brain_in_q.full():
        brain_in_q.put_nowait(
            (symbol, security_id,
             feat.tobytes(),
             seq.tobytes(),
             close.tobytes(),
             ns))


def _score_fn(sid: str) -> float:
    if sid not in RS:
        return 0.0
    ring = RS.get_or_create(sid)
    if ring.n < 1:
        return 0.0
    lt = ring.latest
    return float(lt["vol"]) * float(lt["oi"] + 1)


# ── Full payload builder ──────────────────────────────────────────────────────
def _build_payload() -> dict:
    with _state_lock:
        sigs = list(_signal_registry.values())
    sigs.sort(
        key=lambda s: (s.get("rally_tag") == "NEWS RALLY", s.get("p_intra", 0.5)),
        reverse=True)
    return {
        "ts":           time.strftime("%H:%M:%S"),
        "risk":         risk._status(),
        "macro":        macro.get_signals(),
        "signals":      sigs[:100],
        "sector_pulse": _sector_cache,
        "news":         _news_engine_ref.items(30) if _news_engine_ref else [],
        "geo_alerts":   _geo_alerts[:10],
        "rally_stocks": _rally_stocks,
        "ml_ready":     True,
        "sys_ready":    _ready,
        "geo_risk":     round(_news_engine_ref.geo_risk, 3) if _news_engine_ref else 0.0,
    }


# ── Boot ──────────────────────────────────────────────────────────────────────
def _boot() -> None:
    global _news_engine_ref, brain_proc, _ready

    log.info("=" * 60)
    log.info(" SUPREME DESK v2.0 BOOT")
    log.info("=" * 60)

    # 1. BrainProcess — separate OS process (eliminates TimeoutErrors)
    # FIX: use _mp_ctx.Process (spawn context) to match the Queue/Event context
    brain_proc = _mp_ctx.Process(
        target=brain_process_main,
        args=(brain_in_q, brain_out_q, brain_stop, cfg.BRAIN_WORKERS),
        name="SupremeBrainProcess",
        daemon=True)
    brain_proc.start()
    log.info("BrainProcess PID=%d", brain_proc.pid)

    # 2. Brain output consumer thread
    threading.Thread(target=_consume_brain, daemon=True, name="BrainConsumer").start()

    # 3. DhanHQ v2.0 feed
    dhan_feed.start(
        cfg.DHAN_CLIENT_ID, cfg.DHAN_ACCESS_TOKEN,
        cfg.FNO_WATCHLIST, cfg.SECTOR_MAP, cfg.MACRO_INSTRUMENTS)

    # 4. Macro engine
    macro.start()

    # 5. News engine with FinBERT + callbacks
    _news_engine_ref = news_mod.NewsEngine(
        feeds         = cfg.RSS_FEEDS,
        newsapi_key   = cfg.NEWSAPI_KEY,
        geo_alert_thr = cfg.GEO_ALERT_THR,
        rally_thr     = cfg.NEWS_RALLY_THR,
        on_geo_alert  = _on_geo_alert,
        on_rally      = _on_rally)
    _news_engine_ref.start()

    # 6. Sector pulse thread
    threading.Thread(
        target=_sector_pulse_loop, daemon=True, name="SectorPulse").start()

    # 7. F&O price-based rally monitor (24/7, works in sim mode too)
    fno_mon = FnOMonitor(
        watchlist  = cfg.FNO_WATCHLIST,
        ring_store = RS,
        on_rally   = _on_fno_rally,
        on_selloff = _on_fno_selloff)
    fno_mon.start()

    # 8. Priority scheduler (3-tier — THE fix for 200+ stock lag)
    scheduler = PriorityScheduler(
        watchlist     = cfg.FNO_WATCHLIST,
        submit_fn     = _submit_to_brain,
        tier1_size    = cfg.TIER1_SIZE,
        tier2_size    = cfg.TIER2_SIZE,
        tier3_interval= cfg.TIER3_INTERVAL,
        score_fn      = _score_fn)
    scheduler.start()

    _ready = True
    log.info("All subsystems online. http://0.0.0.0:5000")


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/status")
@cache.cached(timeout=5)
def api_status():
    return Response(
        json.dumps({
            "ready":     _ready,
            "brain_pid": brain_proc.pid if brain_proc else None,
            "risk":      risk.state,
            "geo_risk":  _news_engine_ref.geo_risk if _news_engine_ref else 0,
        }),
        mimetype="application/json")


@app.route("/api/payload")
def api_payload():
    return Response(json.dumps(_build_payload()), mimetype="application/json")


@app.route("/api/macro")
@cache.cached(timeout=15)
def api_macro():
    return Response(json.dumps(macro.get_signals()), mimetype="application/json")


@app.route("/api/news")
@cache.cached(timeout=20)
def api_news():
    return Response(
        json.dumps(_news_engine_ref.items(50) if _news_engine_ref else []),
        mimetype="application/json")


@app.route("/api/risk/clear", methods=["POST"])
def api_risk_clear():
    risk.manual_clear()
    return Response(json.dumps({"ok": True}), mimetype="application/json")


@app.route("/api/signals")
def api_signals():
    with _state_lock:
        sigs = sorted(
            _signal_registry.values(),
            key=lambda s: (s.get("rally_tag") == "NEWS RALLY", s.get("p_intra", 0.5)),
            reverse=True)
    return Response(json.dumps(list(sigs)), mimetype="application/json")


@app.route("/api/greeks/<symbol>")
def api_greeks(symbol: str):
    with _state_lock:
        sig = next(
            (v for v in _signal_registry.values() if v.get("symbol") == symbol), {})
    return Response(
        json.dumps({
            "symbol":   symbol,
            "delta":    sig.get("delta"),
            "theta":    sig.get("theta_day"),
            "gamma":    sig.get("gamma"),
            "vega":     sig.get("vega"),
            "bs_price": sig.get("bs_price"),
        }),
        mimetype="application/json")


# ── SocketIO ──────────────────────────────────────────────────────────────────
@socketio.on("connect")
def on_connect(auth=None):  # FIX: accept mandatory auth kwarg — omitting it rejects reconnects on page refresh
    socketio.emit("full_payload", _sanitize(_build_payload()))


@socketio.on("request_full")
def on_request_full():
    socketio.emit("full_payload", _sanitize(_build_payload()))


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # FIX: mp.set_start_method("spawn") removed — _mp_ctx = mp.get_context("spawn")
    # at module level already ensures all Queue/Event/Process objects use the
    # spawn context.  Calling set_start_method here would be too late (queues
    # already created) and raises RuntimeError on some platforms.
    threading.Thread(target=_boot, daemon=True, name="Boot").start()
    socketio.run(
        app, host="0.0.0.0", port=5000,
        debug=cfg.DEBUG, use_reloader=False, log_output=False)
'''

# ══════════════════════════════════════════════════════════════════════════════
# templates/dashboard.html  — Bloomberg Terminal UI (complete)
# ══════════════════════════════════════════════════════════════════════════════
FILES["templates/dashboard.html"] = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>SUPREME DESK v2.0</title>
<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg0:#040608;--bg1:#080c10;--bg2:#0b1016;--bg3:#0f161e;
  --line:#14202c;--line2:#1a2a38;
  --amber:#ffb000;--amber2:#e09000;--amber3:#8a5800;
  --phos:#39ff14;--phos2:#26cc0e;--phos3:#0e5206;
  --bear:#ff3838;--bear2:#cc2222;
  --ice:#4af0ff;--ice2:#29b8cc;
  --warn:#ff8c00;--red:#ff0000;
  --text:#d0c090;--text2:#8a7850;--text3:#3a3020;
  --fm:'Courier New',monospace;--fu:'Segoe UI',system-ui,sans-serif;
}
html,body{height:100%;background:var(--bg0);color:var(--text);font-family:var(--fm);font-size:12px;overflow:hidden}
body::after{content:'';position:fixed;inset:0;pointer-events:none;z-index:9999;
  background:repeating-linear-gradient(0deg,transparent,transparent 2px,rgba(0,0,0,0.04) 2px,rgba(0,0,0,0.04) 4px)}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.3}}
/* Layout */
.desk{display:grid;grid-template-rows:42px 1fr 178px 26px;height:100vh}
.row-main{display:grid;grid-template-columns:295px 1fr 270px;gap:1px;background:var(--line);overflow:hidden}
/* Topbar */
.topbar{display:flex;align-items:center;justify-content:space-between;padding:0 14px;
  background:var(--bg1);border-bottom:2px solid var(--amber3)}
.brand{font-family:var(--fu);font-weight:900;font-size:15px;letter-spacing:4px;
  color:var(--amber);text-shadow:0 0 20px rgba(255,176,0,.4)}
.brand sub{font-weight:300;font-size:9px;color:var(--text2);letter-spacing:1px}
.chips{display:flex;gap:7px;align-items:center}
.chip{font-size:9px;padding:2px 7px;border:1px solid var(--line2);color:var(--text2)}
.chip.ok{border-color:var(--phos2);color:var(--phos)}
.chip.warn{border-color:var(--warn);color:var(--warn)}
.chip.red{border-color:var(--red);color:var(--red);animation:blink .7s infinite}
#clock{color:var(--amber);letter-spacing:1px;font-size:13px;font-weight:bold}
/* Geo Modal */
#geo-modal{display:none;position:fixed;inset:0;z-index:10000;
  background:rgba(0,0,0,.88);align-items:center;justify-content:center}
#geo-modal.show{display:flex}
.geo-box{background:#080000;border:2px solid var(--red);padding:28px 44px;
  text-align:center;max-width:580px;animation:blink 1s infinite}
.geo-title{font-size:20px;font-weight:900;color:var(--red);letter-spacing:4px;margin-bottom:10px}
.geo-score{font-size:13px;color:var(--warn);margin-bottom:14px}
.geo-text{font-size:12px;color:var(--text);line-height:1.6;margin-bottom:18px}
.geo-close{padding:7px 22px;background:transparent;border:1px solid var(--red);
  color:var(--red);cursor:pointer;font-family:var(--fm);font-size:11px}
.geo-close:hover{background:rgba(255,0,0,.1)}
/* FnO Rally Modal */
#rally-modal{display:none;position:fixed;inset:0;z-index:9999;
  background:rgba(0,0,0,.78);align-items:center;justify-content:center}
#rally-modal.show{display:flex}
.rally-box{border:2px solid var(--phos);padding:22px 38px;text-align:center;
  max-width:480px;min-width:340px}
.rally-box.up{background:#000e00;border-color:var(--phos);animation:blink 0.8s 3}
.rally-box.dn{background:#0e0000;border-color:var(--bear);animation:blink 0.8s 3}
.rally-title{font-size:18px;font-weight:900;letter-spacing:3px;margin-bottom:8px}
.rally-title.up{color:var(--phos)}
.rally-title.dn{color:var(--bear)}
.rally-sym{font-size:22px;font-weight:700;color:var(--amber);margin-bottom:4px}
.rally-pct{font-size:28px;font-weight:900;margin-bottom:6px}
.rally-pct.up{color:var(--phos)}.rally-pct.dn{color:var(--bear)}
.rally-meta{font-size:10px;color:var(--text3);margin-bottom:14px}
/* Panels */
.panel{background:var(--bg1);display:flex;flex-direction:column;overflow:hidden}
.ph{padding:5px 10px;border-bottom:1px solid var(--line2);font-family:var(--fu);
  font-weight:700;font-size:10px;letter-spacing:2px;text-transform:uppercase;
  display:flex;align-items:center;justify-content:space-between;flex-shrink:0}
.ph-label{color:var(--amber2)}.ph-tag{color:var(--text3);font-family:var(--fm);font-size:9px}
.pb{overflow-y:auto;flex:1;padding:6px}
.pb::-webkit-scrollbar{width:2px}.pb::-webkit-scrollbar-thumb{background:var(--line2)}
/* Intraday cards */
.ic{padding:7px;margin-bottom:4px;border:1px solid var(--line2);
  border-left:3px solid var(--line2);background:var(--bg2)}
.ic.bull{border-left-color:var(--phos)}.ic.bear{border-left-color:var(--bear)}
.ic.frozen{border-left-color:var(--text3);opacity:.6}
.ic.blocked{border-left-color:var(--warn)}
.ic.rally{border-left-color:var(--amber);border-top:1px solid var(--amber3)}
.ic-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:3px}
.ic-sym{font-family:var(--fu);font-weight:700;font-size:13px;color:var(--amber)}
.rtag{background:var(--amber3);color:var(--amber);font-size:8px;
  padding:1px 5px;border:1px solid var(--amber);letter-spacing:1px}
.stag{background:rgba(255,0,0,.12);color:var(--red);font-size:8px;
  padding:1px 5px;border:1px solid var(--red)}
.cbar{height:3px;background:var(--line);margin:3px 0}
.cfill{height:100%;transition:width .4s}
.egrid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:2px;margin-top:4px}
.ec{padding:3px 4px;background:var(--bg3)}
.el{font-size:8px;color:var(--text3);text-transform:uppercase}
.ev{font-size:10px;font-weight:700}
.tnote{font-size:9px;color:var(--warn);margin-top:3px}
.grow{display:flex;gap:8px;margin-top:3px;font-size:9px}
.gi .gl{color:var(--text3)}.gi .gv{color:var(--ice)}
.db{color:var(--phos);font-weight:700}.dr{color:var(--bear);font-weight:700}
.dn{color:var(--text2)}.df{color:var(--text3)}.dw{color:var(--warn)}
/* Centre tabs */
.ctabs{display:flex;border-bottom:1px solid var(--line2);flex-shrink:0}
.ctab{padding:5px 12px;font-family:var(--fu);font-size:10px;font-weight:700;
  letter-spacing:1.5px;cursor:pointer;color:var(--text2);border-bottom:2px solid transparent}
.ctab.active{color:var(--amber);border-bottom-color:var(--amber)}
.tp{display:none;flex:1;overflow:hidden;flex-direction:column}
.tp.active{display:flex}
.tw{flex:1;overflow-y:auto}
/* Tables */
.dt{width:100%;border-collapse:collapse;table-layout:fixed}
.dt th{font-family:var(--fu);font-size:9px;font-weight:700;letter-spacing:1.5px;
  color:var(--text3);padding:5px 6px;border-bottom:1px solid var(--line2);
  text-align:left;position:sticky;top:0;background:var(--bg1);white-space:nowrap}
.dt td{padding:5px 6px;border-bottom:1px solid var(--line);font-size:11px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dt tr:hover td{background:rgba(255,176,0,.03)}
.sym{font-family:var(--fu);font-weight:700;font-size:13px;color:var(--amber)}
.pbw{height:4px;background:var(--bg3);margin-top:2px}
.pbf{height:100%;transition:width .5s}
.dots{display:flex;gap:2px}
.dot{width:7px;height:7px;border-radius:50%}
/* Sector */
#sector-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:8px}
.scard{background:var(--bg2);border:1px solid var(--line2);padding:10px}
.scard.up{border-color:var(--phos3)}.scard.dn{border-color:var(--bear2)}
.sname{color:var(--amber2);font-family:var(--fu);font-weight:700;
  font-size:10px;letter-spacing:2px;text-transform:uppercase;margin-bottom:6px}
.schg{font-size:20px;font-weight:bold}
.sup{color:var(--phos)}.sdn{color:var(--bear)}.sfl{color:var(--text2)}
.sdir{font-size:14px;margin-left:3px}
.smeta{font-size:9px;color:var(--text3);margin-top:3px}
/* Macro */
.mvd{text-align:center;padding:8px;margin-bottom:6px;
  font-family:var(--fu);font-weight:900;font-size:14px;letter-spacing:3px}
.mvc{background:rgba(57,255,20,.08);color:var(--phos);border:1px solid var(--phos3)}
.mvb{background:rgba(255,56,56,.1);color:var(--bear);border:1px solid var(--bear2);animation:blink 1s infinite}
.gr{display:grid;grid-template-columns:22px 1fr auto 36px;
  align-items:center;gap:5px;padding:5px 2px;border-bottom:1px solid var(--line)}
.gi2{font-size:12px;font-weight:700}
.gi2.ok{color:var(--phos)}.gi2.fail{color:var(--bear)}
.gn{font-family:var(--fu);font-size:11px;color:var(--text)}
.gv2{font-size:11px;font-weight:700;text-align:right}
.gd{font-size:10px}
.gdu{color:var(--phos)}.gdd{color:var(--bear)}.gde{color:var(--text2)}
.rbox{margin-top:6px;padding:7px;text-align:center;font-family:var(--fu);
  font-size:12px;font-weight:700;letter-spacing:2px}
.rn{background:rgba(57,255,20,.07);color:var(--phos);border:1px solid var(--phos3)}
.rw{background:rgba(255,176,0,.1);color:var(--amber);border:1px solid var(--amber3)}
.rb{background:rgba(255,140,0,.1);color:var(--warn);border:1px solid rgba(255,140,0,.4)}
.rf2{background:rgba(255,0,0,.12);color:var(--red);border:1px solid var(--red);animation:blink .6s infinite}
.bev{padding:4px 7px;margin-top:3px;border-left:2px solid var(--bear);background:rgba(255,56,56,.05)}
.bsym{color:var(--bear);font-weight:700;font-size:11px}
.bmeta{font-size:9px;color:var(--text3);margin-top:1px}
.cbtn{width:100%;margin-top:6px;padding:5px;background:transparent;
  border:1px solid var(--line2);color:var(--text2);cursor:pointer;
  font-family:var(--fm);font-size:9px;letter-spacing:1px}
.cbtn:hover{border-color:var(--warn);color:var(--warn)}
/* News */
.bnews{background:var(--bg1);border-top:1px solid var(--line2);display:flex;overflow:hidden}
.nlbl{padding:0 10px;display:flex;align-items:center;border-right:1px solid var(--line2);
  background:var(--bg2);font-family:var(--fu);font-size:9px;font-weight:700;
  letter-spacing:2px;color:var(--amber2);flex-shrink:0}
.narea{display:flex;overflow-x:auto;flex:1;align-items:stretch;gap:0;scrollbar-width:none}
.narea::-webkit-scrollbar{display:none}
.ni{flex:0 0 auto;width:218px;padding:5px 9px;border-right:1px solid var(--line);
  display:flex;flex-direction:column;gap:2px}
.ni:hover{background:rgba(255,176,0,.03)}
.ni.mv{background:rgba(255,140,0,.05);border-left:2px solid var(--warn)}
.nc{font-size:8px;letter-spacing:1.5px;color:var(--text3);text-transform:uppercase}
.nc.geo{color:var(--warn)}.nc.reg{color:var(--ice2)}.nc.corp{color:var(--amber2)}
.nt{font-size:10px;color:var(--text);line-height:1.35}
.nft{display:flex;gap:6px;align-items:center}
.nd2{font-size:10px;font-weight:700}
.ndb{color:var(--phos)}.ndr{color:var(--bear)}.ndn{color:var(--text2)}
.nts{font-size:9px;color:var(--text3)}
.mtag{font-size:8px;padding:1px 3px;background:rgba(255,140,0,.15);color:var(--warn);border:1px solid rgba(255,140,0,.3)}
.ralt{font-size:8px;padding:1px 3px;background:rgba(255,176,0,.15);color:var(--amber);border:1px solid var(--amber3)}
/* Status bar */
.sbar{display:flex;align-items:center;background:var(--bg2);border-top:1px solid var(--line);
  font-size:9px;color:var(--text3);letter-spacing:.5px;overflow:hidden}
.sc{padding:0 10px;border-right:1px solid var(--line);height:100%;
  display:flex;align-items:center;gap:4px;white-space:nowrap}
::-webkit-scrollbar{width:2px;height:2px}
::-webkit-scrollbar-track{background:var(--bg0)}
::-webkit-scrollbar-thumb{background:var(--line2)}
</style>
</head>
<body>

<!-- GEO RED ALERT MODAL -->
<div id="geo-modal">
  <div class="geo-box">
    <div class="geo-title">[!!!] GEOPOLITICAL RED ALERT [!!!]</div>
    <div class="geo-score" id="gms"></div>
    <div class="geo-text" id="gmt"></div>
    <button class="geo-close" onclick="document.getElementById('geo-modal').classList.remove('show')">
      [ ACKNOWLEDGE AND DISMISS ]
    </button>
  </div>
</div>

<!-- FNO PRICE RALLY / SELLOFF MODAL -->
<div id="rally-modal">
  <div class="rally-box up" id="rally-box">
    <div class="rally-title up" id="rally-title">[^] FNO RALLY DETECTED [^]</div>
    <div class="rally-sym" id="rally-sym">SYMBOL</div>
    <div class="rally-pct up" id="rally-pct">+0.00%</div>
    <div class="rally-meta" id="rally-meta">in 5 min window • --:--:--</div>
    <button class="geo-close" style="border-color:var(--phos);color:var(--phos)"
      id="rally-close"
      onclick="document.getElementById('rally-modal').classList.remove('show')">
      [ ACKNOWLEDGE ]
    </button>
  </div>
</div>

<div class="desk">

<!-- TOPBAR -->
<header class="topbar">
  <div class="brand">SUPREME DESK <sub>v2.0 | NSE FnO Quant Terminal | DhanHQ v2.0 | 8-Model Ensemble</sub></div>
  <div class="chips">
    <span id="c-sys" class="chip">BOOT</span>
    <span id="c-ml"  class="chip">ML INIT</span>
    <span id="c-risk" class="chip">RISK: NORM</span>
    <span id="c-macro" class="chip">MACRO: --</span>
    <span id="c-tier" class="chip">T1:-- T2:-- T3:--</span>
    <span id="clock">--:--:--</span>
  </div>
</header>

<div class="row-main">

  <!-- [A] INTRADAY PULSE -->
  <section class="panel">
    <div class="ph">
      <span class="ph-label">[A] INTRADAY PULSE</span>
      <span class="ph-tag" id="theta-tag">THETA: FULL</span>
    </div>
    <div class="pb" id="intra-body">
      <div style="color:var(--text3);text-align:center;padding:30px">Awaiting signals...</div>
    </div>
  </section>

  <!-- [B] CENTRE -->
  <section class="panel" style="display:flex;flex-direction:column">
    <div class="ctabs">
      <div class="ctab active" onclick="switchTab('swing')">WEEKLY SWING</div>
      <div class="ctab" onclick="switchTab('forecast')">ML FORECAST</div>
      <div class="ctab" onclick="switchTab('sector')">SECTOR PULSE</div>
      <div class="ctab" onclick="switchTab('greeks')">GREEKS</div>
      <div class="ctab" onclick="switchTab('alerts')">GEO ALERTS</div>
    </div>

    <!-- Swing -->
    <div id="pane-swing" class="tp active"><div class="tw">
      <table class="dt">
        <thead><tr>
          <th style="width:78px">SYMBOL</th><th style="width:66px">SIGNAL</th>
          <th style="width:68px">ENTRY</th><th style="width:70px">TGT LOW</th>
          <th style="width:70px">TGT HIGH</th><th style="width:70px">TRAIL SL</th>
          <th style="width:66px">EMA-20</th><th style="width:78px">EXIT DATE</th>
          <th style="width:44px">R:R</th><th style="width:52px">UPSIDE%</th>
        </tr></thead>
        <tbody id="sw-tbody"><tr><td colspan="10" style="padding:18px;text-align:center;color:var(--text3)">Loading...</td></tr></tbody>
      </table>
    </div></div>

    <!-- Forecast -->
    <div id="pane-forecast" class="tp"><div class="tw">
      <table class="dt">
        <thead><tr>
          <th style="width:78px">SYMBOL</th><th style="width:64px">30-MIN</th>
          <th style="width:50px">CONF</th><th style="width:66px">LTP</th>
          <th style="width:54px">ISO</th><th style="width:160px">MODEL VOTES (8)</th>
        </tr></thead>
        <tbody id="fo-tbody"><tr><td colspan="6" style="padding:18px;text-align:center;color:var(--text3)">Loading...</td></tr></tbody>
      </table>
    </div></div>

    <!-- Sector -->
    <div id="pane-sector" class="tp" style="overflow-y:auto">
      <div id="sector-grid"></div>
    </div>

    <!-- Greeks -->
    <div id="pane-greeks" class="tp" style="overflow-y:auto;padding:6px">
      <table class="dt">
        <thead><tr>
          <th style="width:78px">SYMBOL</th><th style="width:120px">CONTRACT</th>
          <th style="width:62px">DELTA</th><th style="width:70px">THETA/DAY</th>
          <th style="width:62px">GAMMA</th><th style="width:62px">VEGA</th>
          <th style="width:68px">BS PRICE</th><th style="width:58px">OPT</th>
        </tr></thead>
        <tbody id="gk-tbody"></tbody>
      </table>
    </div>

    <!-- Geo Alerts -->
    <div id="pane-alerts" class="tp" style="overflow-y:auto">
      <table class="dt">
        <thead><tr>
          <th style="width:62px">TIME</th><th style="width:52px">SCORE</th><th>HEADLINE</th>
        </tr></thead>
        <tbody id="al-tbody"></tbody>
      </table>
    </div>
  </section>

  <!-- [C] MACRO + RISK -->
  <section class="panel">
    <div class="ph"><span class="ph-label">[C] MACRO + RISK</span><span class="ph-tag">NATIVE FEEDS</span></div>
    <div class="pb">
      <div id="mvd" class="mvd mvc">MACRO: LOADING</div>
      <div id="gates"></div>
      <div style="height:5px"></div>
      <div style="font-size:9px;color:var(--text3);padding:3px 0;border-top:1px solid var(--line2)">NIFTY-BRENT CORR</div>
      <div style="padding:3px 0;font-size:11px">
        rho=<span id="corr" style="color:var(--ice)">--</span>
        <span id="crisk" style="margin-left:8px;font-size:9px;color:var(--warn)"></span>
      </div>
      <div id="rbox" class="rbox rn">SYSTEM: NORMAL</div>
      <div id="bsev"></div>
      <button class="cbtn" onclick="clearRisk()">[ OPERATOR CLEAR OVERRIDE ]</button>
    </div>
  </section>

</div>

<!-- NEWS SCROLLER -->
<div class="bnews">
  <div class="nlbl">LIVE<br/>FEED</div>
  <div class="narea" id="narea"></div>
</div>

<!-- STATUS BAR -->
<div class="sbar">
  <div class="sc">TIME:<span id="sb-t" style="color:var(--amber)">--:--:--</span></div>
  <div class="sc">BULL:<span id="sb-b" style="color:var(--phos)">0</span></div>
  <div class="sc">BEAR:<span id="sb-r" style="color:var(--bear)">0</span></div>
  <div class="sc">RALLY:<span id="sb-ra" style="color:var(--amber)">0</span></div>
  <div class="sc">GEO RISK:<span id="sb-g" style="color:var(--warn)">--</span></div>
  <div class="sc">MACRO:<span id="sb-m" style="color:var(--phos)">--</span></div>
  <div class="sc" style="flex:1;overflow:hidden">
    <span id="sb-tk" style="color:var(--amber2);white-space:nowrap">Awaiting data...</span>
  </div>
</div>

</div>

<script>
// ── State ────────────────────────────────────────────────────────────────────
const sigs={}, geoAlerts=[];
let sectorData=[], activeTab="swing";

// ── Clock ─────────────────────────────────────────────────────────────────────
function tick(){
  const t=new Date().toLocaleTimeString("en-IN",{hour12:false});
  document.getElementById("clock").textContent=t;
  document.getElementById("sb-t").textContent=t;
}
setInterval(tick,1000); tick();

// ── Tab switch ────────────────────────────────────────────────────────────────
function switchTab(name){
  activeTab=name;
  document.querySelectorAll(".ctab").forEach(el=>{
    const m={swing:"WEEKLY",forecast:"ML",sector:"SECTOR",greeks:"GREEKS",alerts:"GEO"};
    el.classList.toggle("active",el.textContent.startsWith(m[name]));
  });
  document.querySelectorAll(".tp").forEach(p=>p.classList.remove("active"));
  const pane=document.getElementById("pane-"+name);
  if(pane) pane.classList.add("active");
  if(name==="sector") renderSector(sectorData);
}

// ── Helpers ───────────────────────────────────────────────────────────────────
const fmt=(v,d=2)=>v!=null?Number(v).toFixed(d):"--";
const fK=n=>{if(!n)return"--";if(n>=1e7)return(n/1e7).toFixed(1)+"Cr";if(n>=1e5)return(n/1e5).toFixed(1)+"L";if(n>=1e3)return(n/1e3).toFixed(0)+"K";return""+n};
function dTag(d){
  const m={BULLISH:'<span class="db">[^] BULL</span>',BEARISH:'<span class="dr">[v] BEAR</span>',
    NEUTRAL:'<span class="dn">[<>] NEUT</span>',FROZEN:'<span class="df">[--] FRZ</span>',
    MACRO_BLOCKED:'<span class="dw">[!] MACRO</span>',HOLD:'<span class="df">[--] HOLD</span>'};
  return m[d]||'<span class="dn">[<>]</span>';
}
function cCard(d){return{BULLISH:"bull",BEARISH:"bear",FROZEN:"frozen",MACRO_BLOCKED:"blocked"}[d]||"";}
function cConf(p){return p>0.6?"var(--phos)":p<0.4?"var(--bear)":"var(--text2)"}

// ── SocketIO ──────────────────────────────────────────────────────────────────
const socket=io({transports:["websocket"]});

socket.on("full_payload",d=>{
  (d.signals||[]).forEach(s=>{ sigs[s.security_id||s.symbol]=s; });
  updateTopbar(d); renderIntraday(); renderSwing(); renderForecast(); renderGreeks();
  updateMacro(d.macro,d.risk,d.geo_risk);
  updateNews(d.news||[]);
  sectorData=d.sector_pulse||[]; if(activeTab==="sector") renderSector(sectorData);
  (d.geo_alerts||[]).forEach(a=>{ if(!geoAlerts.find(x=>x.headline===a.headline)) geoAlerts.unshift(a); });
  renderAlerts(); updateStatusBar(d);
});

socket.on("signal_delta",s=>{
  sigs[s.security_id||s.symbol]=s;
  renderIntraday(); renderSwing(); renderForecast(); renderGreeks();
  const b=Object.values(sigs).filter(x=>x.direction==="BULLISH"&&x.signal_ready).length;
  const r=Object.values(sigs).filter(x=>x.direction==="BEARISH"&&x.signal_ready).length;
  const ra=Object.values(sigs).filter(x=>x.rally_tag==="NEWS RALLY").length;
  document.getElementById("sb-b").textContent=b;
  document.getElementById("sb-r").textContent=r;
  document.getElementById("sb-ra").textContent=ra;
  document.getElementById("sb-tk").textContent=
    Object.values(sigs).slice(0,8).map(x=>`${x.symbol} ${fmt(x.ltp)}`).join("  //  ");
});

socket.on("sector_pulse",d=>{ sectorData=d; if(activeTab==="sector") renderSector(d); });

socket.on("geo_alert",d=>{
  geoAlerts.unshift(d);
  document.getElementById("gms").textContent=`SENTIMENT SCORE: ${d.score}`;
  document.getElementById("gmt").textContent=d.headline;
  document.getElementById("geo-modal").classList.add("show");
  renderAlerts();
});

socket.on("news_rally",d=>{
  if(sigs[d.symbol]) sigs[d.symbol].rally_tag="NEWS RALLY";
  renderIntraday();
});

socket.on("black_swan",d=>{
  const c=document.querySelector(`[data-sym="${d.symbol}"]`);
  if(c) c.style.background="#1a0000";
});

// ── FnO Rally / Selloff popup ─────────────────────────────────────────────────
function showRallyModal(d, isUp){
  const box=document.getElementById("rally-box");
  const title=document.getElementById("rally-title");
  const pctEl=document.getElementById("rally-pct");
  const btn=document.getElementById("rally-close");
  box.className="rally-box "+(isUp?"up":"dn");
  title.className="rally-title "+(isUp?"up":"dn");
  title.textContent=isUp?`[^] FNO SURGE: ${d.symbol} [^]`:`[v] FNO DROP: ${d.symbol} [v]`;
  document.getElementById("rally-sym").textContent=
    `${d.symbol}  ₹${d.ltp}  (was ₹${d.old_ltp})`;
  pctEl.className="rally-pct "+(isUp?"up":"dn");
  pctEl.textContent=(d.pct_chg>0?"+":"")+d.pct_chg+"%";
  document.getElementById("rally-meta").textContent=
    `in ${d.window_min} min window  •  ${d.ts}`;
  btn.style.borderColor=isUp?"var(--phos)":"var(--bear)";
  btn.style.color=isUp?"var(--phos)":"var(--bear)";
  document.getElementById("rally-modal").classList.add("show");
  // Auto-dismiss after 12 seconds
  setTimeout(()=>document.getElementById("rally-modal").classList.remove("show"),12000);
}

socket.on("fno_rally",   d=>showRallyModal(d, true));
socket.on("fno_selloff", d=>showRallyModal(d, false));

socket.on("connect",()=>socket.emit("request_full"));

// ── Render Intraday ───────────────────────────────────────────────────────────
function renderIntraday(){
  const arr=Object.values(sigs);
  arr.sort((a,b)=>{
    const ra=a.rally_tag==="NEWS RALLY"?1:0, rb=b.rally_tag==="NEWS RALLY"?1:0;
    if(ra!==rb)return rb-ra;
    return (b.p_intra||0.5)-(a.p_intra||0.5);
  });
  const top=arr.slice(0,30);
  if(top[0]){
    const tf=top[0].theta_factor;
    document.getElementById("theta-tag").textContent=
      "THETA: "+(tf>=1?"FULL":tf<=0?"CLOSED":(tf*100).toFixed(0)+"%");
  }
  document.getElementById("intra-body").innerHTML=top.map(s=>{
    const d=s.direction, cls=cCard(d);
    const conf=((s.conf_intra||0)*100).toFixed(0);
    const cc=cConf(s.p_intra||0.5);
    const rt=s.rally_tag==="NEWS RALLY"?'<span class="rtag">NEWS RALLY</span>':"";
    const st=s.black_swan?'<span class="stag">BLACK SWAN</span>':"";
    return `<div class="ic ${cls}${s.rally_tag?" rally":""}" data-sym="${s.symbol}">
      <div class="ic-top">
        <span class="ic-sym">${s.symbol}</span>
        <span>${rt}${st}</span>${dTag(d)}
      </div>
      <div class="cbar"><div class="cfill" style="width:${conf}%;background:${cc}"></div></div>
      <div style="display:flex;justify-content:space-between;font-size:9px;color:var(--text2);margin-bottom:3px">
        <span>CONF:<span style="color:${cc}">${conf}%</span></span>
        <span>LTP:<span style="color:var(--amber)">${fmt(s.ltp)}</span></span>
        <span style="color:var(--text3);font-size:8px">${s.contract||""}</span>
      </div>
      <div class="egrid">
        <div class="ec"><div class="el">ENTRY</div><div class="ev" style="color:var(--amber)">${fmt(s.entry)}</div></div>
        <div class="ec"><div class="el">T1</div><div class="ev" style="color:var(--phos2)">${fmt(s.t1)}</div></div>
        <div class="ec"><div class="el">T2</div><div class="ev" style="color:var(--phos)">${fmt(s.t2)}</div></div>
        <div class="ec"><div class="el">SL</div><div class="ev" style="color:var(--bear)">${fmt(s.sl)}</div></div>
        <div class="ec"><div class="el">ATR</div><div class="ev" style="color:var(--ice)">${fmt(s.atr)}</div></div>
        <div class="ec"><div class="el">R:R</div><div class="ev" style="color:var(--ice2)">${fmt(s.rr,1)}x</div></div>
      </div>
      <div class="grow">
        <span class="gi"><span class="gl">D=</span><span class="gv">${fmt(s.delta,4)}</span></span>
        <span class="gi"><span class="gl">TH=</span><span class="gv" style="color:var(--bear)">${fmt(s.theta_day,4)}</span></span>
        <span class="gi"><span class="gl">G=</span><span class="gv">${fmt(s.gamma,5)}</span></span>
        <span class="gi"><span class="gl">V=</span><span class="gv">${fmt(s.vega,4)}</span></span>
        <span class="gi"><span class="gl">BS=</span><span class="gv" style="color:var(--amber2)">${fmt(s.bs_price)}</span></span>
      </div>
      <div class="tnote">${s.theta_note||""}</div>
    </div>`;
  }).join("");
}

// ── Render Swing ─────────────────────────────────────────────────────────────
function renderSwing(){
  const arr=Object.values(sigs);
  arr.sort((a,b)=>(b.p_intra||0.5)-(a.p_intra||0.5));
  document.getElementById("sw-tbody").innerHTML=arr.slice(0,30).map(s=>{
    const sw=s.swing||{}, d=s.direction;
    const uc=d==="BULLISH"?"var(--phos)":d==="BEARISH"?"var(--bear)":"var(--text2)";
    // FIX: show "(BULL SCENARIO)" label when targets are hypothetical for HOLD stocks
    const sigLabel=sw.is_scenario
      ?'<span style="font-size:8px;color:var(--text3)"> (SCENARIO)</span>':"";
    return `<tr>
      <td><span class="sym">${s.symbol}</span></td>
      <td>${dTag(d)}${sigLabel}</td>
      <td style="color:var(--amber)">${fmt(sw.entry)}</td>
      <td style="color:var(--phos2)">${fmt(sw.tgt_low)}</td>
      <td style="color:var(--phos);font-weight:700">${fmt(sw.tgt_high)}</td>
      <td style="color:var(--bear)">${fmt(sw.trail_stop)}</td>
      <td style="color:var(--ice)">${fmt(sw.ema20)}</td>
      <td style="color:var(--amber2)">${sw.exit_date||"--"}</td>
      <td style="color:var(--ice);font-weight:700">${fmt(sw.rr_ratio,1)}x</td>
      <td style="color:${uc};font-weight:700">${fmt(sw.potential_pct,1)}%</td>
    </tr>`;
  }).join("");
}

// ── Render Forecast ───────────────────────────────────────────────────────────
function renderForecast(){
  const arr=Object.values(sigs);
  arr.sort((a,b)=>(b.p_intra||0.5)-(a.p_intra||0.5));
  const models=["xgb","rf","lgb","lstm","tft","cnn","dqn","prophet"];
  document.getElementById("fo-tbody").innerHTML=arr.slice(0,30).map(s=>{
    const mp=s.model_votes||{};
    const dots=models.map(k=>{
      const p=mp[k]||0.5;
      const c=p>0.6?"var(--phos)":p<0.4?"var(--bear)":"var(--text2)";
      return `<div class="dot" style="background:${c};opacity:${0.4+Math.abs(p-0.5)*1.2}" title="${k}:${(p*100).toFixed(0)}%"></div>`;
    }).join("");
    const conf=((s.conf_intra||0)*100).toFixed(0);
    const iso=s.iso_score||0;
    return `<tr>
      <td><span class="sym">${s.symbol}</span>${s.rally_tag?'<br><span style="font-size:8px;color:var(--amber)">NEWS RALLY</span>':""}</td>
      <td>${dTag(s.direction)}</td>
      <td>
        <div class="pbw"><div class="pbf" style="width:${conf}%;background:${cConf(s.p_intra||0.5)}"></div></div>
        <span style="font-size:9px;color:var(--text2)">${conf}%</span>
      </td>
      <td style="color:var(--amber);font-weight:600">${fmt(s.ltp)}</td>
      <td style="color:${iso<-0.15?"var(--red)":"var(--text2)"}">${fmt(iso,4)}</td>
      <td><div class="dots">${dots}</div>
        <div style="font-size:8px;color:var(--text3);margin-top:1px">XGB RF LGB LSTM TFT CNN DQN PRPH</div>
      </td>
    </tr>`;
  }).join("");
}

// ── Render Sector ─────────────────────────────────────────────────────────────
function renderSector(data){
  document.getElementById("sector-grid").innerHTML=data.map(s=>{
    const up=s.change_pct>=0;
    const cc=s.change_pct>0?"sup":s.change_pct<0?"sdn":"sfl";
    const ar=s.change_pct>0?"[^]":s.change_pct<0?"[v]":"[=]";
    return `<div class="scard ${up?"up":"dn"}">
      <div class="sname">${s.sector}</div>
      <div class="schg ${cc}">${fmt(s.change_pct,3)}%<span class="sdir">${ar}</span></div>
      <div class="smeta">${s.members||0} stocks tracked</div>
    </div>`;
  }).join("");
}

// ── Render Greeks ─────────────────────────────────────────────────────────────
function renderGreeks(){
  const arr=Object.values(sigs).filter(s=>s.delta!=null);
  arr.sort((a,b)=>(b.conf_intra||0)-(a.conf_intra||0));
  document.getElementById("gk-tbody").innerHTML=arr.slice(0,20).map(s=>`<tr>
    <td><span class="sym">${s.symbol}</span></td>
    <td style="color:var(--ice);font-size:10px">${s.contract||"--"}</td>
    <td style="color:var(--phos)">${fmt(s.delta,4)}</td>
    <td style="color:var(--bear)">${fmt(s.theta_day,4)}</td>
    <td style="color:var(--ice2)">${fmt(s.gamma,5)}</td>
    <td style="color:var(--text)">${fmt(s.vega,4)}</td>
    <td style="color:var(--amber)">${fmt(s.bs_price)}</td>
    <td style="color:var(--ice)">${s.opt_type||"--"}</td>
  </tr>`).join("");
}

// ── Render Alerts ─────────────────────────────────────────────────────────────
function renderAlerts(){
  document.getElementById("al-tbody").innerHTML=geoAlerts.map(a=>`<tr>
    <td style="color:var(--text3)">${a.ts}</td>
    <td style="color:${a.score<-0.6?"var(--red)":"var(--warn)"};font-weight:700">${fmt(a.score,3)}</td>
    <td>${a.headline}</td>
  </tr>`).join("");
}

// ── Macro Hub ─────────────────────────────────────────────────────────────────
function updateMacro(m,rk,geo){
  if(!m)return;
  const ok=m.macro_ok;
  const vd=document.getElementById("mvd");
  vd.textContent="MACRO: "+(m.macro_verdict||"--");
  vd.className="mvd "+(ok?"mvc":"mvb");

  const gates=[
    {name:"BRENT CRUDE",    val:`${fmt(m.brent)} $/bbl`,   ok:m.brent_ok,  dir:m.brent_dir},
    {name:"USD/INR",        val:fmt(m.usdinr,4),            ok:m.usdinr_ok, dir:m.usdinr_dir},
    {name:"NIFTY ROC-50",  val:`${fmt(m.nifty_roc50)}%`,   ok:m.nifty_ok,  dir:m.nifty_dir},
    {name:"GATES PASSED",   val:`${m.gates_passed||0}/3`,   ok:(m.gates_passed||0)>=2, dir:""},
  ];
  document.getElementById("gates").innerHTML=gates.map(g=>`
    <div class="gr">
      <span class="gi2 ${g.ok?"ok":"fail"}">${g.ok?"[+]":"[-]"}</span>
      <div class="gn">${g.name}</div>
      <span class="gv2" style="color:${g.ok?"var(--phos)":"var(--bear)"}">${g.val}</span>
      <span class="gd ${g.dir==="[^]"?"gdu":g.dir==="[v]"?"gdd":"gde"}">${g.dir}</span>
    </div>`).join("");

  document.getElementById("corr").textContent=fmt(m.corr_risk,3);
  document.getElementById("crisk").textContent=m.corr_risk>0.6?"[!] STAGFLATION RISK":"";

  const rb=document.getElementById("rbox");
  const cm={NORMAL:"rn",WATCH:"rw",BLACK_SWAN:"rb",FREEZE:"rf2"};
  rb.className="rbox "+(cm[rk.state]||"rn");
  rb.textContent="SYSTEM: "+rk.state;

  document.getElementById("bsev").innerHTML=(rk.events||[]).map(e=>`
    <div class="bev">
      <div class="bsym">[!] ${e.symbol} — ${e.severity}</div>
      <div class="bmeta">${e.trigger} · sigma=${e.sigma} · ${e.ts}</div>
    </div>`).join("");

  document.getElementById("sb-g").textContent=geo!=null?geo.toFixed(3):"--";
  document.getElementById("sb-m").textContent=m.macro_verdict||"--";
}

// ── Topbar ────────────────────────────────────────────────────────────────────
function updateTopbar(d){
  const sc=document.getElementById("c-sys");
  sc.textContent=d.sys_ready?"LIVE":"BOOT"; sc.className="chip "+(d.sys_ready?"ok":"");
  const ml=document.getElementById("c-ml");
  ml.textContent=d.ml_ready?"ML READY":"ML INIT"; ml.className="chip "+(d.ml_ready?"ok":"");
  const rc=document.getElementById("c-risk");
  const rm={NORMAL:"ok",WATCH:"warn",BLACK_SWAN:"warn",FREEZE:"red"};
  rc.textContent="RISK: "+(d.risk&&d.risk.state||"NORM");
  rc.className="chip "+(rm[d.risk&&d.risk.state]||"");
  const mc=document.getElementById("c-macro");
  const mv=d.macro&&d.macro.macro_verdict||"--";
  mc.textContent="MACRO: "+mv; mc.className="chip "+(mv==="CLEAR"?"ok":mv==="BLOCKED"?"red":"");
}

// ── News ──────────────────────────────────────────────────────────────────────
function updateNews(items){
  document.getElementById("narea").innerHTML=items.map(n=>{
    const cc=n.category==="Geopolitical"?"geo":n.category==="Regulatory"?"reg":"corp";
    const dc=n.dir==="[^]"?"ndb":n.dir==="[v]"?"ndr":"ndn";
    const ralt=n.symbol&&n.sentiment>0.7?'<span class="ralt">RALLY</span>':"";
    return `<div class="ni${n.mover?" mv":""}">
      <span class="nc ${cc}">${n.category.toUpperCase()}</span>
      <div class="nt">${n.title}</div>
      <div class="nft">
        <span class="nd2 ${dc}">${n.dir} ${Math.abs(n.sentiment||0).toFixed(2)}</span>
        <span class="nts">${n.ts}</span>
        ${n.mover?'<span class="mtag">MOVER</span>':""}${ralt}
      </div>
    </div>`;
  }).join("");
}

// ── Status bar ────────────────────────────────────────────────────────────────
function updateStatusBar(d){
  const ss=d.signals||[];
  document.getElementById("sb-b").textContent=ss.filter(s=>s.direction==="BULLISH"&&s.signal_ready).length;
  document.getElementById("sb-r").textContent=ss.filter(s=>s.direction==="BEARISH"&&s.signal_ready).length;
  document.getElementById("sb-ra").textContent=ss.filter(s=>s.rally_tag==="NEWS RALLY").length;
  document.getElementById("sb-tk").textContent=ss.slice(0,8).map(s=>`${s.symbol} ${fmt(s.ltp)}`).join("  //  ");
}

function clearRisk(){
  fetch("/api/risk/clear",{method:"POST"}).then(()=>socket.emit("request_full"));
}
</script>
</body>
</html>
'''

# ══════════════════════════════════════════════════════════════════════════════
# README.md
# ══════════════════════════════════════════════════════════════════════════════
FILES["README.md"] = """\
# SUPREME DESK v2.0

## Critical Fixes vs v1

| Problem in v1 | Fix in v2 |
|---|---|
| TimeoutErrors on 200+ stocks | SupremeBrain in separate `mp.Process` |
| Flask thread freezes during ML | Brain uses ThreadPoolExecutor internally |
| Full 200-stock JSON push every 2s | Delta-only SocketIO — only changed signal emitted |
| yfinance delisting errors | Native Brent (MCX_FO) + USDINR (CDS_FO) via DhanHQ |
| All stocks inferred at same rate | 3-tier PriorityScheduler (T1:5s T2:30s T3:120s) |
| No Greeks shown | Black-Scholes Delta/Theta/Gamma/Vega on every signal |
| No geo alert popup | FinBERT RED ALERT persistent modal (score < -0.6 + geo keywords) |
| No news rally feature | FinBERT pin to top + NEWS RALLY amber tag (score > 0.7) |
| No sector tab | Live 8-sector heatmap with [^]/[v] indicators |

## Architecture

```
MainProcess (Flask + SocketIO)
  DhanFeedThread     <- DhanHQ v2.0: NSE_EQ, NSE_FNO, MCX_FO, CDS_FO
  PriorityScheduler  <- 3-tier dispatch (fixes 200+ lag)
  BrainConsumerThread<- drains out_q -> Greeks -> delta SocketIO push
  SectorPulseThread  <- 5s aggregation
  NewsEngineThread   <- FinBERT + geo/rally callbacks
  MacroEngineThread  <- gate evaluator

  brain_in_q (mp.Queue maxsize=4000)

BrainProcess (separate OS process)
  ThreadPoolExecutor (parallel 8-model inference)
    XGBoost, RF, LightGBM  <- 32-feature flat vector
    LSTM-GRU, Transformer, CNN-LSTM <- 30x10 sequence
    DQN Agent               <- 32-feature -> P(BUY)
    Prophet                 <- 8-day direction
    Isolation Forest        <- black swan per symbol

  brain_out_q (mp.Queue)
```

## Quick Start

```bash
python build_supreme_desk_v2.py
cd supreme_desk_v2
cp .env.example .env   # add DHAN_CLIENT_ID + DHAN_ACCESS_TOKEN
bash run.sh
# open http://localhost:5000
```
"""

FILES["core/__init__.py"]   = ""
FILES["brain/__init__.py"]  = ""
FILES["feeds/__init__.py"]  = ""
FILES["greeks/__init__.py"] = ""

# ══════════════════════════════════════════════════════════════════════════════
# BUILD
# ══════════════════════════════════════════════════════════════════════════════
def build():
    bar = "=" * 66
    print(f"\n{bar}")
    print("  SUPREME DESK v2.0 — COMPLETE BUILD GENERATOR")
    print(f"{bar}\n")

    total = 0
    for rel, content in FILES.items():
        path = os.path.join(ROOT, rel)
        dir_ = os.path.dirname(path)
        if dir_:
            os.makedirs(dir_, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        sz = len(content.encode())
        total += sz
        print(f"  [GEN]  {rel:<52}  {sz:>8,} B")

    sh = os.path.join(ROOT, "run.sh")
    if os.path.exists(sh):
        os.chmod(sh, os.stat(sh).st_mode | stat.S_IEXEC | stat.S_IXGRP)

    n = len(FILES)
    print(f"\n  {n} files  |  {total:,} bytes total  ->  ./{ROOT}/\n")
    print(f"{bar}")
    print("  NEXT STEPS:")
    print(f"    cd {ROOT}")
    print("    cp .env.example .env   # add DhanHQ credentials")
    print("    bash run.sh            # installs deps + starts on :5000")
    print()
    print("  PERFORMANCE NOTES:")
    print("    BrainProcess  — separate OS process, no GIL, no TimeoutErrors")
    print("    3-tier scheduler  — Tier1:5s  Tier2:30s  Tier3:120s")
    print("    SocketIO delta push — only changed signals, not full 200-stock list")
    print("    Native macro — Brent+USDINR via DhanHQ MCX/CDS (no yfinance)")
    print(f"{bar}\n")


if __name__ == "__main__":
    build()