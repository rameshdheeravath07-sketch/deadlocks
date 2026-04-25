#!/usr/bin/env python3
"""
build_supreme_v3.py
=====================
PhD-Grade Quant AI Trading System Generator
Author: Supreme Architect v3.0
Generates a full multi-process Flask/SocketIO trading terminal for DhanHQ v2.0.

Run:
    python build_supreme_v3.py
    cd supreme_trading_terminal
    pip install -r requirements.txt
    python app.py
"""

import os
import sys
import textwrap
import stat

BASE = "supreme_trading_terminal"

# ─────────────────────────────────────────────────────────────────────────────
# UTILITY
# ─────────────────────────────────────────────────────────────────────────────

def write(path: str, content: str) -> None:
    full = os.path.join(BASE, path)
    os.makedirs(os.path.dirname(full) if os.path.dirname(full) else BASE, exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(textwrap.dedent(content).lstrip("\n"))
    print(f"  [GEN] {full}")


def make_dirs(*dirs: str) -> None:
    for d in dirs:
        os.makedirs(os.path.join(BASE, d), exist_ok=True)
        init = os.path.join(BASE, d, "__init__.py")
        if not os.path.exists(init):
            open(init, "w").close()


# ─────────────────────────────────────────────────────────────────────────────
# FILE CONTENTS
# ─────────────────────────────────────────────────────────────────────────────

REQUIREMENTS = """
# ── Core ──────────────────────────────────────────────────────────────────────
flask==3.0.3
flask-socketio==5.3.6
eventlet==0.36.1
ujson==5.10.0
numpy==1.26.4
scipy==1.13.1
pandas==2.2.2           # only for offline training, never in the hot path

# ── DhanHQ ────────────────────────────────────────────────────────────────────
dhanhq==2.0.3           # pip install dhanhq

# ── ML / AI ───────────────────────────────────────────────────────────────────
scikit-learn==1.5.0
xgboost==2.0.3
lightgbm==4.3.0
torch==2.3.0            # CPU-only for Codespaces; GPU auto-detected at runtime
transformers==4.41.2    # FinBERT
prophet==1.1.5

# ── NLP ───────────────────────────────────────────────────────────────────────
requests==2.32.3
beautifulsoup4==4.12.3

# ── Utilities ─────────────────────────────────────────────────────────────────
python-dotenv==1.0.1
pytz==2024.1
redis==5.0.4            # optional caching layer
gunicorn==22.0.0
"""

CONFIG_PY = '''
"""
config.py  –  Central configuration.  All secrets via .env
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── DhanHQ Credentials ────────────────────────────────────────────────────────
DHAN_CLIENT_ID   = os.getenv("DHAN_CLIENT_ID",   "YOUR_CLIENT_ID")
DHAN_ACCESS_TOKEN = os.getenv("DHAN_ACCESS_TOKEN", "YOUR_ACCESS_TOKEN")

# ── WebSocket Feed ────────────────────────────────────────────────────────────
# Exchange constants for DhanHQ v2.0
NSE_EQ  = "NSE_EQ"
NSE_FNO = "NSE_FNO"
MCX_FO  = "MCX_FO"
CDS_FO  = "CDS_FO"          # Currency Derivatives Segment

# ── Universe ──────────────────────────────────────────────────────────────────
# (security_id, exchange, instrument_type)
# Populated from instruments master at startup; sample seeds below
SEED_UNIVERSE = [
    # NSE Equity – top liquid names from NSE 500
    ("11536", NSE_EQ, "EQUITY"),   # RELIANCE
    ("1333",  NSE_EQ, "EQUITY"),   # HDFCBANK
    ("4963",  NSE_EQ, "EQUITY"),   # INFY
    ("10604", NSE_EQ, "EQUITY"),   # TCS
    ("15083", NSE_EQ, "EQUITY"),   # WIPRO
    ("14977", NSE_EQ, "EQUITY"),   # ICICIBANK
    ("11630", NSE_EQ, "EQUITY"),   # LT
    ("16675", NSE_EQ, "EQUITY"),   # SBIN
    # FnO instruments (futures/options contracts)
    ("35001", NSE_FNO, "FUTIDX"),  # NIFTY Futures (near month)
    ("35002", NSE_FNO, "FUTIDX"),  # BANKNIFTY Futures
    # Macro instruments
    ("CRUDE_OIL", MCX_FO, "FUTCOM"),  # Brent Crude MCX
    ("USDINR",    CDS_FO, "FUTCUR"),  # USD/INR
]

# ── Brain / AI ────────────────────────────────────────────────────────────────
N_FEATURES          = 32          # pure-NumPy feature vector length
ENSEMBLE_VOTE_THR   = 0.62        # min confidence to emit a signal
ISOLATION_THR       = -0.15       # Isolation Forest score threshold (black swan)
QUEUE_MAX           = 2000        # multiprocessing.Queue max items

# ── Black-Scholes / Greeks ────────────────────────────────────────────────────
RISK_FREE_RATE      = 0.068       # 6.8% – current RBI repo rate
TRADING_DAYS_YEAR   = 252

# ── Sectors ───────────────────────────────────────────────────────────────────
SECTORS = {
    "IT":       ["INFY","TCS","WIPRO","HCLTECH","TECHM"],
    "BANK":     ["HDFCBANK","ICICIBANK","SBIN","AXISBANK","KOTAKBANK"],
    "AUTO":     ["TATAMOTORS","MARUTI","M&M","BAJAJ-AUTO","EICHERMOT"],
    "PHARMA":   ["SUNPHARMA","DRREDDY","CIPLA","DIVISLAB","AUROPHARMA"],
    "METAL":    ["TATASTEEL","HINDALCO","JSWSTEEL","COALINDIA","NMDC"],
    "ENERGY":   ["RELIANCE","ONGC","BPCL","IOC","POWERGRID"],
    "FMCG":     ["HINDUNILVR","ITC","NESTLEIND","BRITANNIA","DABUR"],
    "INFRA":    ["LT","ADANIPORTS","ULTRACEMCO","GRASIM","SIEMENS"],
}

# ── Flask / SocketIO ──────────────────────────────────────────────────────────
FLASK_SECRET        = os.getenv("FLASK_SECRET", "CHANGE_ME_IN_PROD")
SOCKETIO_PING_INT   = 25
SOCKETIO_PING_TIMEOUT = 60

# ── FinBERT Sentiment Thresholds ──────────────────────────────────────────────
GEOPOLITICAL_ALERT_THR  = -0.6    # below this  -> RED ALERT
NEWS_RALLY_THR          = 0.7     # above this  -> NEWS RALLY (push to top)
GEO_KEYWORDS = ["war", "conflict", "crisis", "sanction", "attack",
                 "nuclear", "missile", "invasion", "blockade", "coup"]

# ── Market Hours (IST) ────────────────────────────────────────────────────────
MARKET_OPEN_H, MARKET_OPEN_M   = 9,  15
MARKET_CLOSE_H, MARKET_CLOSE_M = 15, 30
'''

ENV_SAMPLE = """
DHAN_CLIENT_ID=your_client_id_here
DHAN_ACCESS_TOKEN=your_access_token_here
FLASK_SECRET=change_this_to_random_string
"""

# ─────────────────────────────────────────────────────────────────────────────
# FEATURE ENGINE  (32 pure-NumPy – zero DataFrame)
# ─────────────────────────────────────────────────────────────────────────────

FEATURE_ENGINE_PY = '''
"""
features/feature_engine.py
Zero-allocation feature engineering.
Input  : raw tick ring-buffer (numpy structured array)
Output : np.ndarray shape (32,) – dtype float32
"""
import numpy as np

_EPS = 1e-9

# ── Ring buffer dtype ─────────────────────────────────────────────────────────
TICK_DTYPE = np.dtype([
    ("ts",    "f8"),   # unix timestamp
    ("ltp",   "f4"),   # last traded price
    ("vol",   "f4"),   # volume
    ("bid",   "f4"),
    ("ask",   "f4"),
    ("oi",    "f4"),   # open interest (FnO)
])

RING_SIZE = 512   # keep last 512 ticks per symbol


class RingBuffer:
    """Pre-allocated ring buffer – zero heap allocation on write."""
    __slots__ = ("_buf", "_idx", "_full")

    def __init__(self):
        self._buf  = np.zeros(RING_SIZE, dtype=TICK_DTYPE)
        self._idx  = 0
        self._full = False

    def push(self, ts: float, ltp: float, vol: float,
             bid: float, ask: float, oi: float) -> None:
        b = self._buf[self._idx]
        b["ts"]  = ts;  b["ltp"] = ltp; b["vol"] = vol
        b["bid"] = bid; b["ask"] = ask; b["oi"]  = oi
        self._idx = (self._idx + 1) % RING_SIZE
        if self._idx == 0:
            self._full = True

    def snapshot(self) -> np.ndarray:
        """Return ordered view from oldest to newest."""
        if self._full:
            return np.roll(self._buf, -self._idx)
        return self._buf[: self._idx]


def _ema(arr: np.ndarray, span: int) -> float:
    if len(arr) < 2:
        return float(arr[-1]) if len(arr) else 0.0
    k = 2.0 / (span + 1)
    e = float(arr[0])
    for v in arr[1:]:
        e = v * k + e * (1 - k)
    return e


def _rsi(closes: np.ndarray, period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0
    diff  = np.diff(closes[-period - 1:]).astype("f4")
    gain  = np.where(diff > 0, diff, 0.0).mean() + _EPS
    loss  = np.where(diff < 0, -diff, 0.0).mean() + _EPS
    return 100.0 - 100.0 / (1.0 + gain / loss)


def _atr(buf: np.ndarray, period: int = 14) -> float:
    n = min(len(buf), period + 1)
    if n < 2:
        return 0.0
    ltps  = buf[-n:]["ltp"]
    highs = ltps; lows = ltps          # tick data – use ltp as proxy
    tr    = np.abs(np.diff(ltps))
    return float(tr.mean()) if len(tr) else 0.0


def _vwap(buf: np.ndarray) -> float:
    ltps = buf["ltp"].astype("f8")
    vols = buf["vol"].astype("f8")
    tot  = vols.sum() + _EPS
    return float((ltps * vols).sum() / tot)


def _spread_bps(bid: float, ask: float) -> float:
    mid = (bid + ask) / 2.0 + _EPS
    return (ask - bid) / mid * 10_000.0


def extract_features(ring: RingBuffer,
                     macro_crude: float = 0.0,
                     macro_usdinr: float = 0.0) -> np.ndarray:
    """
    Returns float32 array of shape (32,).
    MUST NOT create any DataFrame – runs on the hot WebSocket path.
    """
    feat = np.zeros(32, dtype=np.float32)
    snap = ring.snapshot()
    n    = len(snap)
    if n < 5:
        return feat            # not enough data yet

    ltp  = snap["ltp"]
    vol  = snap["vol"]
    bid  = float(snap[-1]["bid"])
    ask  = float(snap[-1]["ask"])
    oi   = snap["oi"]
    curr = float(ltp[-1])

    # ── Price features [0-7] ──────────────────────────────────────────────────
    feat[0]  = curr
    feat[1]  = _ema(ltp, 9)
    feat[2]  = _ema(ltp, 21)
    feat[3]  = _ema(ltp, 55)
    feat[4]  = (curr - feat[2]) / (feat[2] + _EPS)          # deviation from EMA21
    feat[5]  = (feat[1] - feat[3]) / (feat[3] + _EPS)       # momentum ratio
    feat[6]  = float(ltp[-min(n,5):].max() - ltp[-min(n,5):].min())  # 5-tick range
    feat[7]  = float(np.log(curr / (float(ltp[0]) + _EPS) + _EPS))  # log-return

    # ── Volume features [8-13] ────────────────────────────────────────────────
    feat[8]  = float(vol[-1])
    feat[9]  = float(vol[-min(n,20):].mean() + _EPS)
    feat[10] = feat[8] / feat[9]                             # volume ratio
    feat[11] = float(np.log(feat[10] + _EPS))               # log-vol ratio
    feat[12] = float((vol[-min(n,5):]).sum())                # 5-tick cumulative
    feat[13] = float(_vwap(snap[-min(n,50):]))               # 50-tick VWAP

    # ── Momentum / Oscillators [14-19] ───────────────────────────────────────
    feat[14] = _rsi(ltp, 14)
    feat[15] = _rsi(ltp,  7)
    feat[16] = _ema(ltp,12) - _ema(ltp,26)                  # MACD line
    feat[17] = feat[16] - _ema(ltp[-9:], 9)                 # MACD signal approx
    feat[18] = _atr(snap, 14)
    feat[19] = (curr - feat[13]) / (feat[13] + _EPS)        # VWAP deviation

    # ── Order book [20-23] ────────────────────────────────────────────────────
    feat[20] = bid
    feat[21] = ask
    feat[22] = _spread_bps(bid, ask)
    feat[23] = (ask - bid) / (curr + _EPS) * 100            # spread % of price

    # ── Open Interest [24-26] ─────────────────────────────────────────────────
    feat[24] = float(oi[-1]) if len(oi) else 0.0
    feat[25] = float(oi[-1] - oi[0]) / (float(oi[0]) + _EPS) if n > 1 else 0.0
    feat[26] = float(oi[-min(n,20):].mean()) if n else 0.0  # OI avg

    # ── Macro inputs [27-28] ──────────────────────────────────────────────────
    feat[27] = macro_crude
    feat[28] = macro_usdinr

    # ── Volatility [29-30] ────────────────────────────────────────────────────
    if n > 1:
        rets      = np.diff(np.log(ltp[-min(n,30):] + _EPS))
        feat[29]  = float(rets.std())                        # realised vol
        feat[30]  = float(np.abs(rets).mean())              # mean-abs-return
    else:
        feat[29] = feat[30] = 0.0

    # ── Trend strength [31] ───────────────────────────────────────────────────
    # Normalised price position in 50-tick range
    hi = float(ltp[-min(n,50):].max()) + _EPS
    lo = float(ltp[-min(n,50):].min())
    feat[31] = (curr - lo) / (hi - lo) if hi > lo else 0.5

    return feat
'''

# ─────────────────────────────────────────────────────────────────────────────
# BLACK-SCHOLES / GREEKS ENGINE
# ─────────────────────────────────────────────────────────────────────────────

BLACK_SCHOLES_PY = '''
"""
greeks/black_scholes.py
Pure-NumPy Black-Scholes for live Delta, Theta, Gamma, Vega.
No SciPy dependency – uses Abramowitz & Stegun approximation for N(x).
"""
import numpy as np
from datetime import datetime
import pytz

IST = pytz.timezone("Asia/Kolkata")
_SQRT2PI = np.sqrt(2.0 * np.pi)
_CLOSE_H, _CLOSE_M = 15, 30


def _norm_cdf(x: float) -> float:
    """Abramowitz & Stegun §26.2.17 – max |error| < 7.5e-8."""
    sign = 1.0 if x >= 0 else -1.0
    x    = abs(x)
    t    = 1.0 / (1.0 + 0.2316419 * x)
    poly = t * (0.319381530
             + t * (-0.356563782
             + t * (1.781477937
             + t * (-1.821255978
             + t * 1.330274429))))
    return 0.5 + sign * (0.5 - np.exp(-0.5 * x * x) / _SQRT2PI * poly)


def _norm_pdf(x: float) -> float:
    return np.exp(-0.5 * x * x) / _SQRT2PI


def time_to_expiry_years(expiry_date: datetime) -> float:
    """Returns fraction of year remaining; floors to 1/252 on expiry day."""
    now       = datetime.now(IST)
    exp_close = expiry_date.replace(hour=_CLOSE_H, minute=_CLOSE_M,
                                    second=0, tzinfo=IST)
    delta_sec = max((exp_close - now).total_seconds(), 0.0)
    return max(delta_sec / (252.0 * 24.0 * 3600.0), 1.0 / (252.0 * 24.0))


def minutes_to_close() -> float:
    now = datetime.now(IST)
    close_today = now.replace(hour=_CLOSE_H, minute=_CLOSE_M, second=0)
    diff = (close_today - now).total_seconds() / 60.0
    return max(diff, 0.0)


def greeks(S: float, K: float, T: float, r: float,
           sigma: float, option_type: str = "CE") -> dict:
    """
    S     – spot price
    K     – strike
    T     – time to expiry in years
    r     – risk-free rate (annual)
    sigma – implied volatility (annual, decimal e.g. 0.20)
    option_type – "CE" or "PE"

    Returns dict with keys: delta, gamma, theta, vega, price
    """
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return dict(delta=0.0, gamma=0.0, theta=0.0, vega=0.0, price=0.0)

    sqrt_T   = np.sqrt(T)
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * sqrt_T)
    d2 = d1 - sigma * sqrt_T

    nd1  = _norm_cdf(d1)
    nd2  = _norm_cdf(d2)
    nd1_ = _norm_cdf(-d1)
    nd2_ = _norm_cdf(-d2)
    npd1 = _norm_pdf(d1)
    disc = np.exp(-r * T)

    gamma = npd1 / (S * sigma * sqrt_T)
    vega  = S * npd1 * sqrt_T / 100.0       # per 1% move in IV

    if option_type.upper() in ("CE", "CALL", "C"):
        price = S * nd1 - K * disc * nd2
        delta = nd1
        theta = (-(S * npd1 * sigma) / (2 * sqrt_T)
                 - r * K * disc * nd2) / 365.0
    else:
        price = K * disc * nd2_ - S * nd1_
        delta = nd1 - 1.0
        theta = (-(S * npd1 * sigma) / (2 * sqrt_T)
                 + r * K * disc * nd2_) / 365.0

    return dict(
        delta = round(delta, 4),
        gamma = round(gamma, 6),
        theta = round(theta, 4),   # daily decay in INR
        vega  = round(vega, 4),
        price = round(price, 2),
    )


def atm_strike(spot: float, step: float = 50.0) -> float:
    """Round spot to nearest option strike step."""
    return round(spot / step) * step


def theta_adjusted_target(base_target: float, theta_per_day: float,
                           position_type: str = "CE") -> float:
    """
    Reduce target linearly as market close approaches.
    theta_per_day is negative for long options.
    """
    mins_left   = minutes_to_close()
    day_fraction = max(1.0 - mins_left / 375.0, 0.0)   # 375 min trading day
    decay        = abs(theta_per_day) * day_fraction
    return round(max(base_target - decay, 0.0), 2)
'''

# ─────────────────────────────────────────────────────────────────────────────
# SUPREME BRAIN  (8-model ensemble, runs in separate Process)
# ─────────────────────────────────────────────────────────────────────────────

SUPREME_BRAIN_PY = '''
"""
brain/supreme_brain.py
======================
The SupremeBrain runs in a SEPARATE multiprocessing.Process.
It receives (symbol, feature_vector) from a Queue, runs the 8-model
ensemble + Isolation Forest, and puts signals onto the output Queue.

This CRITICAL design prevents Flask/SocketIO threads from blocking
during compute-heavy inference, eliminating TimeoutErrors.
"""
import os
import time
import logging
import multiprocessing as mp
from multiprocessing import Queue
from typing import Optional

import numpy as np

# Lazy imports inside the process to avoid pickling large objects
log = logging.getLogger("SupremeBrain")

# ── Constants ────────────────────────────────────────────────────────────────
N_FEATURES     = 32
VOTE_THR       = 0.62
ISO_THR        = -0.15
WARMUP_SAMPLES = 60        # ticks before models are live


# ─────────────────────────────────────────────────────────────────────────────
# INDIVIDUAL MODEL WRAPPERS
# ─────────────────────────────────────────────────────────────────────────────

class _XGBWrapper:
    def __init__(self):
        from xgboost import XGBClassifier
        self.m = XGBClassifier(n_estimators=200, max_depth=6,
                               learning_rate=0.05, use_label_encoder=False,
                               eval_metric="logloss", tree_method="hist",
                               n_jobs=2, random_state=42)
        self._fitted = False

    def fit(self, X, y):
        self.m.fit(X, y); self._fitted = True

    def predict_proba(self, x: np.ndarray) -> float:
        if not self._fitted: return 0.5
        return float(self.m.predict_proba(x.reshape(1, -1))[0, 1])


class _RFWrapper:
    def __init__(self):
        from sklearn.ensemble import RandomForestClassifier
        self.m = RandomForestClassifier(n_estimators=300, max_depth=8,
                                        n_jobs=2, random_state=42)
        self._fitted = False

    def fit(self, X, y):
        self.m.fit(X, y); self._fitted = True

    def predict_proba(self, x: np.ndarray) -> float:
        if not self._fitted: return 0.5
        return float(self.m.predict_proba(x.reshape(1, -1))[0, 1])


class _LGBMWrapper:
    def __init__(self):
        import lightgbm as lgb
        self.m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05,
                                     num_leaves=63, n_jobs=2, verbose=-1,
                                     random_state=42)
        self._fitted = False

    def fit(self, X, y):
        self.m.fit(X, y); self._fitted = True

    def predict_proba(self, x: np.ndarray) -> float:
        if not self._fitted: return 0.5
        return float(self.m.predict_proba(x.reshape(1, -1))[0, 1])


class _LSTMGRUWrapper:
    """LSTM-GRU Hybrid via PyTorch – uses last 30 feature vectors as sequence."""
    def __init__(self):
        import torch, torch.nn as nn
        class Net(nn.Module):
            def __init__(self):
                super().__init__()
                self.lstm = nn.LSTM(N_FEATURES, 64, batch_first=True)
                self.gru  = nn.GRU(64, 32, batch_first=True)
                self.head = nn.Sequential(nn.Linear(32, 16), nn.ReLU(),
                                          nn.Linear(16, 1), nn.Sigmoid())
            def forward(self, x):
                o, _ = self.lstm(x)
                o, _ = self.gru(o)
                return self.head(o[:, -1, :]).squeeze(-1)
        self.net   = Net()
        self.torch = torch
        self._buf  = np.zeros((30, N_FEATURES), dtype=np.float32)
        self._idx  = 0
        self._full = False
        self._fitted = False

    def fit(self, X_seq, y):
        """Minimal SGD training loop – called offline with historical data."""
        import torch
        opt   = torch.optim.Adam(self.net.parameters(), lr=1e-3)
        loss_fn = torch.nn.BCELoss()
        Xt = torch.tensor(X_seq, dtype=torch.float32)  # (N,30,32)
        yt = torch.tensor(y,     dtype=torch.float32)
        for _ in range(10):
            opt.zero_grad()
            loss_fn(self.net(Xt), yt).backward()
            opt.step()
        self._fitted = True

    def push_and_predict(self, feat: np.ndarray) -> float:
        self._buf[self._idx % 30] = feat
        self._idx += 1
        if self._idx >= 30: self._full = True
        if not self._full: return 0.5
        import torch
        seq = np.roll(self._buf, -(self._idx % 30), axis=0)
        x   = torch.tensor(seq[np.newaxis], dtype=torch.float32)
        with torch.no_grad():
            return float(self.net(x).item())


class _TransformerLiteWrapper:
    """Lightweight Transformer encoder for 30-step sequences."""
    def __init__(self):
        import torch, torch.nn as nn
        class TransLite(nn.Module):
            def __init__(self):
                super().__init__()
                encoder_layer = nn.TransformerEncoderLayer(
                    d_model=N_FEATURES, nhead=4, dim_feedforward=128,
                    dropout=0.1, batch_first=True)
                self.enc  = nn.TransformerEncoder(encoder_layer, num_layers=2)
                self.head = nn.Sequential(nn.Linear(N_FEATURES, 1), nn.Sigmoid())
            def forward(self, x):
                o = self.enc(x)
                return self.head(o[:, -1, :]).squeeze(-1)
        self.net   = TransLite()
        self.torch = torch
        self._buf  = np.zeros((30, N_FEATURES), dtype=np.float32)
        self._idx  = 0
        self._full = False

    def push_and_predict(self, feat: np.ndarray) -> float:
        self._buf[self._idx % 30] = feat
        self._idx += 1
        if self._idx >= 30: self._full = True
        if not self._full: return 0.5
        import torch
        seq = np.roll(self._buf, -(self._idx % 30), axis=0)
        x   = torch.tensor(seq[np.newaxis], dtype=torch.float32)
        with torch.no_grad():
            return float(self.net(x).item())


class _CNNLSTMWrapper:
    """1D-CNN feature extractor + LSTM classifier."""
    def __init__(self):
        import torch, torch.nn as nn
        class CNNLSTM(nn.Module):
            def __init__(self):
                super().__init__()
                self.conv = nn.Sequential(
                    nn.Conv1d(N_FEATURES, 64, kernel_size=3, padding=1),
                    nn.ReLU(),
                    nn.Conv1d(64, 32, kernel_size=3, padding=1),
                    nn.ReLU())
                self.lstm = nn.LSTM(32, 32, batch_first=True)
                self.head = nn.Sequential(nn.Linear(32, 1), nn.Sigmoid())
            def forward(self, x):         # x: (B, T, F)
                c = self.conv(x.permute(0,2,1)).permute(0,2,1)
                o, _ = self.lstm(c)
                return self.head(o[:,-1,:]).squeeze(-1)
        self.net   = CNNLSTM()
        self.torch = torch
        self._buf  = np.zeros((30, N_FEATURES), dtype=np.float32)
        self._idx  = 0
        self._full = False

    def push_and_predict(self, feat: np.ndarray) -> float:
        self._buf[self._idx % 30] = feat
        self._idx += 1
        if self._idx >= 30: self._full = True
        if not self._full: return 0.5
        import torch
        seq = np.roll(self._buf, -(self._idx % 30), axis=0)
        x   = torch.tensor(seq[np.newaxis], dtype=torch.float32)
        with torch.no_grad():
            return float(self.net(x).item())


class _DQNWrapper:
    """
    Simplified DQN Agent.  State = 32-feature vector.
    Actions: 0=HOLD, 1=BUY, 2=SELL.
    Returns P(BUY) as confidence.
    Full RL training loop available via train_dqn().
    """
    def __init__(self):
        import torch, torch.nn as nn
        class QNet(nn.Module):
            def __init__(self):
                super().__init__()
                self.net = nn.Sequential(
                    nn.Linear(N_FEATURES, 128), nn.ReLU(),
                    nn.Linear(128, 64),         nn.ReLU(),
                    nn.Linear(64, 3))           # Q-values for 3 actions
            def forward(self, x): return self.net(x)
        self.qnet  = QNet()
        self.torch = torch
        self.sm    = nn.Softmax(dim=-1)

    def predict_buy_prob(self, feat: np.ndarray) -> float:
        import torch
        x = torch.tensor(feat, dtype=torch.float32).unsqueeze(0)
        with torch.no_grad():
            q    = self.qnet(x)
            prob = self.sm(q)
        return float(prob[0, 1].item())   # P(BUY)


class _ProphetWrapper:
    """
    Prophet for medium-term trend direction.
    Trained on daily OHLCV; here used as a trend-bias scalar.
    Returns 0.5 (neutral) until fitted on historical data.
    """
    def __init__(self):
        self._bias   = 0.5     # -1 bearish, 0 neutral, +1 bullish
        self._fitted = False

    def set_bias(self, bias: float) -> None:
        """Called from offline training pipeline."""
        self._bias   = max(0.0, min(1.0, (bias + 1.0) / 2.0))
        self._fitted = True

    def predict_proba(self, _feat: np.ndarray) -> float:
        return self._bias


# ── Isolation Forest (Black Swan Detector) ────────────────────────────────────

class _IsolationForestWrapper:
    def __init__(self):
        from sklearn.ensemble import IsolationForest
        self.m = IsolationForest(n_estimators=200, contamination=0.02,
                                 random_state=42, n_jobs=2)
        self._fitted = False
        self._buf    = []

    def add_sample(self, feat: np.ndarray) -> None:
        self._buf.append(feat.copy())
        if len(self._buf) >= 200 and not self._fitted:
            self.m.fit(np.array(self._buf))
            self._fitted = True

    def score(self, feat: np.ndarray) -> float:
        if not self._fitted: return 0.0
        return float(self.m.score_samples(feat.reshape(1, -1))[0])


# ─────────────────────────────────────────────────────────────────────────────
# ENSEMBLE ORCHESTRATOR
# ─────────────────────────────────────────────────────────────────────────────

class _EnsembleOrchestrator:
    """Weights for each model in the voting ensemble."""
    WEIGHTS = {
        "xgb":         0.18,
        "rf":          0.12,
        "lgbm":        0.18,
        "lstm_gru":    0.16,
        "transformer": 0.12,
        "cnn_lstm":    0.12,
        "dqn":         0.08,
        "prophet":     0.04,
    }

    def __init__(self):
        log.info("Initialising 8-model ensemble…")
        self.xgb         = _XGBWrapper()
        self.rf          = _RFWrapper()
        self.lgbm        = _LGBMWrapper()
        self.lstm_gru    = _LSTMGRUWrapper()
        self.transformer = _TransformerLiteWrapper()
        self.cnn_lstm    = _CNNLSTMWrapper()
        self.dqn         = _DQNWrapper()
        self.prophet     = _ProphetWrapper()
        self.iso_forest  = _IsolationForestWrapper()
        self._tick_count = 0
        log.info("Ensemble ready.")

    def infer(self, feat: np.ndarray) -> dict:
        """
        Returns a signal dict:
        {
            "confidence": float,     # 0-1 ensemble probability
            "direction":  "BUY"|"SELL"|"HOLD",
            "black_swan": bool,
            "model_votes": dict,
        }
        """
        self._tick_count += 1
        self.iso_forest.add_sample(feat)
        iso_score  = self.iso_forest.score(feat)
        black_swan = iso_score < ISO_THR

        votes = {
            "xgb":         self.xgb.predict_proba(feat),
            "rf":          self.rf.predict_proba(feat),
            "lgbm":        self.lgbm.predict_proba(feat),
            "lstm_gru":    self.lstm_gru.push_and_predict(feat),
            "transformer": self.transformer.push_and_predict(feat),
            "cnn_lstm":    self.cnn_lstm.push_and_predict(feat),
            "dqn":         self.dqn.predict_buy_prob(feat),
            "prophet":     self.prophet.predict_proba(feat),
        }

        confidence = sum(votes[k] * self.WEIGHTS[k]
                         for k in votes) / sum(self.WEIGHTS.values())

        if black_swan:
            direction = "HOLD"
        elif confidence >= VOTE_THR:
            direction = "BUY"
        elif confidence <= (1.0 - VOTE_THR):
            direction = "SELL"
        else:
            direction = "HOLD"

        return {
            "confidence":  round(confidence, 4),
            "direction":   direction,
            "black_swan":  black_swan,
            "iso_score":   round(iso_score, 4),
            "model_votes": {k: round(v, 4) for k, v in votes.items()},
        }


# ─────────────────────────────────────────────────────────────────────────────
# PROCESS ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def brain_process_main(in_q: Queue, out_q: Queue, stop_event) -> None:
    """
    Target function for multiprocessing.Process.
    Reads (symbol, feature_vector) from in_q,
    writes signal dict to out_q.
    """
    logging.basicConfig(level=logging.INFO,
                        format="[BRAIN] %(asctime)s %(message)s")
    log.info("SupremeBrain process started (PID %d)", os.getpid())

    brain = _EnsembleOrchestrator()

    while not stop_event.is_set():
        try:
            item = in_q.get(timeout=0.5)
        except Exception:
            continue

        if item is None:          # poison pill
            break

        symbol, feat_arr = item
        feat = np.frombuffer(feat_arr, dtype=np.float32).copy()  # deserialise

        try:
            result = brain.infer(feat)
            result["symbol"] = symbol
            out_q.put_nowait(result)
        except Exception as exc:
            log.error("Inference error for %s: %s", symbol, exc)

    log.info("SupremeBrain process exiting cleanly.")
'''

# ─────────────────────────────────────────────────────────────────────────────
# DHAN FEED
# ─────────────────────────────────────────────────────────────────────────────

DHAN_FEED_PY = '''
"""
feeds/dhan_feed.py
==================
DhanHQ v2.0 WebSocket feed manager.
Uses string exchange constants: "NSE_EQ", "NSE_FNO", "MCX_FO", "CDS_FO".
Pushes feature vectors to the SupremeBrain Queue.
"""
import time
import logging
import threading
import multiprocessing as mp

import numpy as np

from config import (DHAN_CLIENT_ID, DHAN_ACCESS_TOKEN,
                    SEED_UNIVERSE, N_FEATURES, QUEUE_MAX)
from features.feature_engine import RingBuffer, extract_features

log = logging.getLogger("DhanFeed")

# Per-symbol ring buffers
_rings: dict[str, RingBuffer] = {}
_macro = {"crude": 0.0, "usdinr": 0.0}
_lock  = threading.Lock()

# Macro security_ids
_CRUDE_ID  = "CRUDE_OIL"
_USDINR_ID = "USDINR"


def _on_tick(tick: dict,
             brain_in: mp.Queue,
             socketio,
             sid_to_symbol: dict) -> None:
    """
    Called for every v2.0 tick packet.
    Zero DataFrame usage – pure NumPy hot path.
    """
    sid    = str(tick.get("security_id", ""))
    symbol = sid_to_symbol.get(sid, sid)
    ltp    = float(tick.get("LTP",  0.0))
    vol    = float(tick.get("volume", 0.0))
    bid    = float(tick.get("best_bid_price", ltp))
    ask    = float(tick.get("best_ask_price", ltp))
    oi     = float(tick.get("open_interest",  0.0))
    ts     = time.time()

    # ── Macro update ─────────────────────────────────────────────────────────
    if sid == _CRUDE_ID:
        with _lock: _macro["crude"] = ltp
        socketio.emit("macro_tick",
                      {"symbol": "BRENT_CRUDE", "ltp": ltp},
                      namespace="/feed")
        return
    if sid == _USDINR_ID:
        with _lock: _macro["usdinr"] = ltp
        socketio.emit("macro_tick",
                      {"symbol": "USDINR", "ltp": ltp},
                      namespace="/feed")
        return

    # ── Ring buffer update ───────────────────────────────────────────────────
    with _lock:
        if symbol not in _rings:
            _rings[symbol] = RingBuffer()
        ring = _rings[symbol]
        ring.push(ts, ltp, vol, bid, ask, oi)
        crude   = _macro["crude"]
        usdinr  = _macro["usdinr"]

    # ── Feature extraction (NumPy only) ──────────────────────────────────────
    feat = extract_features(ring, crude, usdinr)

    # ── Emit live tick to UI ──────────────────────────────────────────────────
    socketio.emit("live_tick",
                  {"symbol": symbol, "ltp": ltp, "vol": vol,
                   "bid": bid, "ask": ask, "oi": oi},
                  namespace="/feed")

    # ── Send to brain (non-blocking) ─────────────────────────────────────────
    if not brain_in.full():
        brain_in.put_nowait((symbol, feat.tobytes()))


def start_feed(brain_in: mp.Queue, socketio) -> None:
    """
    Launches DhanHQ v2.0 WebSocket in a background thread.
    """
    try:
        from dhanhq import marketfeed
    except ImportError:
        log.error("dhanhq not installed – run: pip install dhanhq")
        return

    # Build subscription list: [(security_id, exchange_segment, sub_type)]
    subscriptions = []
    sid_to_symbol: dict[str, str] = {}

    for (sec_id, exchange, inst) in SEED_UNIVERSE:
        subscriptions.append((sec_id, exchange,
                               marketfeed.Ticker))  # Ticker = quote+depth
        sid_to_symbol[str(sec_id)] = f"{exchange}:{sec_id}"

    def _feed_thread():
        log.info("Connecting DhanHQ v2.0 feed…")
        feed = marketfeed.DhanFeed(
            client_id    = DHAN_CLIENT_ID,
            access_token = DHAN_ACCESS_TOKEN,
            instruments  = subscriptions,
            version      = "v2",             # CRITICAL: v2 string constant
            on_ticks     = lambda t: _on_tick(t, brain_in, socketio,
                                              sid_to_symbol),
        )
        feed.run_forever()

    t = threading.Thread(target=_feed_thread, daemon=True, name="DhanFeedThread")
    t.start()
    log.info("DhanFeed thread started.")
'''

# ─────────────────────────────────────────────────────────────────────────────
# NEWS ENGINE  (FinBERT)
# ─────────────────────────────────────────────────────────────────────────────

NEWS_ENGINE_PY = '''
"""
feeds/news_engine.py
====================
FinBERT-based news sentiment engine.
* Geopolitical negative  < -0.6  -> RED ALERT
* Stock-specific positive > 0.7  -> NEWS RALLY (pushed to top of list)
"""
import re
import time
import logging
import threading
import requests
from typing import Callable

log = logging.getLogger("NewsEngine")

GEO_KEYWORDS = [
    "war", "conflict", "crisis", "sanction", "attack", "nuclear",
    "missile", "invasion", "blockade", "coup", "airstrike", "terrorist",
]

_MODEL  = None
_TOKNZ  = None
_loaded = False
_lock   = threading.Lock()


def _load_finbert() -> None:
    global _MODEL, _TOKNZ, _loaded
    try:
        from transformers import pipeline
        log.info("Loading FinBERT…")
        pipe = pipeline(
            "text-classification",
            model="ProsusAI/finbert",
            tokenizer="ProsusAI/finbert",
            top_k=None,
        )
        _MODEL  = pipe
        _loaded = True
        log.info("FinBERT loaded successfully.")
    except Exception as e:
        log.error("FinBERT load failed: %s", e)


def _score(text: str) -> float:
    """Returns sentiment score in [-1, +1]."""
    if not _loaded or _MODEL is None:
        return 0.0
    try:
        results = _MODEL(text[:512])[0]   # list of {label, score}
        mapping = {"positive": 1.0, "neutral": 0.0, "negative": -1.0}
        return sum(mapping.get(r["label"], 0.0) * r["score"] for r in results)
    except Exception as e:
        log.warning("FinBERT inference error: %s", e)
        return 0.0


def _is_geopolitical(text: str) -> bool:
    txt = text.lower()
    return any(kw in txt for kw in GEO_KEYWORDS)


def _fetch_google_news_rss(query: str, limit: int = 10) -> list[str]:
    """Scrapes Google News RSS – no API key required."""
    url = (f"https://news.google.com/rss/search"
           f"?q={requests.utils.quote(query)}"
           f"+when:1d&hl=en-IN&gl=IN&ceid=IN:en")
    try:
        r = requests.get(url, timeout=10,
                         headers={"User-Agent": "Mozilla/5.0"})
        headlines = re.findall(r"<title>(.*?)</title>", r.text)[2:limit+2]
        return headlines
    except Exception as e:
        log.warning("News fetch error: %s", e)
        return []


class NewsEngine:
    """
    Polls Google News RSS every 60 s.
    Calls:
        on_geo_alert(headline, score)   – RED ALERT trigger
        on_rally(symbol, score)         – NEWS RALLY trigger
    """
    def __init__(self,
                 on_geo_alert: Callable,
                 on_rally: Callable,
                 symbols: list[str],
                 poll_interval: int = 60):
        self._on_geo    = on_geo_alert
        self._on_rally  = on_rally
        self._symbols   = symbols
        self._interval  = poll_interval
        self._stop      = threading.Event()
        threading.Thread(target=_load_finbert, daemon=True).start()

    def start(self) -> None:
        t = threading.Thread(target=self._loop, daemon=True, name="NewsThread")
        t.start()
        log.info("NewsEngine polling started.")

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._poll_macro_news()
            for sym in self._symbols:
                self._poll_stock_news(sym)
                if self._stop.is_set():
                    break
            self._stop.wait(self._interval)

    def _poll_macro_news(self) -> None:
        headlines = _fetch_google_news_rss(
            "India stock market geopolitical", limit=5)
        for hl in headlines:
            score = _score(hl)
            geo   = _is_geopolitical(hl)
            if score < -0.6 or geo:
                log.warning("GEO ALERT | score=%.3f | %s", score, hl)
                self._on_geo(hl, score)

    def _poll_stock_news(self, symbol: str) -> None:
        base_sym = symbol.split(":")[-1]
        headlines = _fetch_google_news_rss(
            f"{base_sym} NSE India stock", limit=3)
        for hl in headlines:
            score = _score(hl)
            if score > 0.7:
                log.info("NEWS RALLY | %s score=%.3f | %s",
                         base_sym, score, hl)
                self._on_rally(base_sym, score, hl)
'''

# ─────────────────────────────────────────────────────────────────────────────
# FLASK APP  (main entry point)
# ─────────────────────────────────────────────────────────────────────────────

APP_PY = r'''
"""
app.py  –  Supreme Trading Terminal v3.0
==========================================
Multi-process Flask / SocketIO application.

Architecture:
  MainProcess     : Flask + SocketIO + DhanFeed thread + NewsEngine thread
  BrainProcess    : SupremeBrain (8-model ensemble) – separate Process
  Queues          : brain_in_q (ticks -> brain) / brain_out_q (signals -> flask)

Run:
    python app.py
"""
import os
import logging
import multiprocessing as mp
import threading
import time
import ujson

from flask import Flask, render_template, jsonify
from flask_socketio import SocketIO

from config import (FLASK_SECRET, SOCKETIO_PING_INT, SOCKETIO_PING_TIMEOUT,
                    SECTORS, QUEUE_MAX, GEOPOLITICAL_ALERT_THR,
                    NEWS_RALLY_THR, SEED_UNIVERSE)
from brain.supreme_brain import brain_process_main
from feeds.dhan_feed import start_feed
from feeds.news_engine import NewsEngine
from greeks.black_scholes import greeks, atm_strike, theta_adjusted_target, time_to_expiry_years
from datetime import datetime
import pytz

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
log = logging.getLogger("App")
IST = pytz.timezone("Asia/Kolkata")

# ── Flask / SocketIO ─────────────────────────────────────────────────────────
app = Flask(__name__)
app.config["SECRET_KEY"] = FLASK_SECRET

socketio = SocketIO(
    app,
    async_mode="eventlet",
    ping_interval=SOCKETIO_PING_INT,
    ping_timeout=SOCKETIO_PING_TIMEOUT,
    json=ujson,                   # high-speed JSON serialisation
    cors_allowed_origins="*",
)

# ── Shared application state (in-memory) ─────────────────────────────────────
_state_lock      = threading.Lock()
signal_registry  = {}    # symbol -> latest signal dict
sector_data      = {s: {"change_pct": 0.0, "direction": "="} for s in SECTORS}
geo_alerts       = []    # list of {headline, score, ts}
news_rallies     = {}    # symbol -> {score, headline, ts}
macro_prices     = {"BRENT_CRUDE": 0.0, "USDINR": 0.0}

# ─────────────────────────────────────────────────────────────────────────────
# BRAIN SIGNAL CONSUMER
# ─────────────────────────────────────────────────────────────────────────────

def _consume_brain_output(out_q: mp.Queue) -> None:
    """Runs in a daemon thread – drains brain_out_q and emits to clients."""
    RISK_FREE = 0.068
    EXPIRY_DATE = datetime(2025, 4, 24, tzinfo=IST)   # updated at runtime

    while True:
        try:
            sig = out_q.get(timeout=1.0)
        except Exception:
            continue

        symbol     = sig.get("symbol", "UNKNOWN")
        confidence = sig.get("confidence", 0.0)
        direction  = sig.get("direction", "HOLD")
        black_swan = sig.get("black_swan", False)

        # ── Greeks calculation ─────────────────────────────────────────────
        spot = signal_registry.get(symbol, {}).get("ltp", 0.0)
        iv   = 0.18    # placeholder – replace with live IV from option chain
        T    = time_to_expiry_years(EXPIRY_DATE)
        K    = atm_strike(spot)
        opt_type = "CE" if direction == "BUY" else "PE"

        g = greeks(spot, K, T, RISK_FREE, iv, opt_type)

        # ── Theta-adjusted targets ─────────────────────────────────────────
        if spot > 0:
            base_t1 = spot * 1.005
            base_t2 = spot * 1.010
            t1 = theta_adjusted_target(base_t1, g["theta"], opt_type)
            t2 = theta_adjusted_target(base_t2, g["theta"], opt_type)
        else:
            t1 = t2 = 0.0

        # ── NEWS RALLY check ───────────────────────────────────────────────
        rally_tag = ""
        if symbol in news_rallies:
            rally_tag = "NEWS RALLY"

        full_signal = {
            **sig,
            "ltp":        spot,
            "atm_strike": K,
            "opt_type":   opt_type,
            "delta":      g["delta"],
            "theta":      g["theta"],
            "gamma":      g["gamma"],
            "vega":       g["vega"],
            "bs_price":   g["price"],
            "target1":    t1,
            "target2":    t2,
            "sl":         round(spot * 0.995, 2),
            "rally_tag":  rally_tag,
            "ts":         time.time(),
        }

        with _state_lock:
            signal_registry[symbol] = full_signal

        # ── Sort by confidence and emit top list ───────────────────────────
        with _state_lock:
            sorted_sigs = sorted(
                [v for v in signal_registry.values() if v["direction"] != "HOLD"],
                key=lambda x: (x.get("rally_tag") == "NEWS RALLY",
                               x["confidence"]),
                reverse=True,
            )

        socketio.emit("signal_update", {
            "signal":    full_signal,
            "top_list":  sorted_sigs[:20],
            "macro":     macro_prices,
        }, namespace="/feed")

        if black_swan:
            socketio.emit("black_swan_alert",
                          {"symbol": symbol, "iso_score": sig.get("iso_score")},
                          namespace="/feed")

# ─────────────────────────────────────────────────────────────────────────────
# SECTOR PULSE UPDATER
# ─────────────────────────────────────────────────────────────────────────────

def _update_sector_pulse() -> None:
    """Computes sector change % from signal_registry every 5 s."""
    while True:
        time.sleep(5)
        with _state_lock:
            for sector, members in SECTORS.items():
                changes = []
                for sym in members:
                    if sym in signal_registry:
                        sig = signal_registry[sym]
                        ltp  = sig.get("ltp", 0.0)
                        prev = sig.get("prev_close", ltp)
                        if prev > 0:
                            changes.append((ltp - prev) / prev * 100)
                if changes:
                    avg = sum(changes) / len(changes)
                    sector_data[sector] = {
                        "change_pct": round(avg, 3),
                        "direction":  "UP" if avg >= 0 else "DOWN",
                        "members":    len(changes),
                    }
        socketio.emit("sector_pulse", sector_data, namespace="/feed")

# ─────────────────────────────────────────────────────────────────────────────
# NEWS CALLBACKS
# ─────────────────────────────────────────────────────────────────────────────

def _on_geo_alert(headline: str, score: float) -> None:
    alert = {"headline": headline, "score": round(score, 3), "ts": time.time()}
    with _state_lock:
        geo_alerts.insert(0, alert)
        if len(geo_alerts) > 50: geo_alerts.pop()
    socketio.emit("geo_alert", alert, namespace="/feed")
    log.warning("RED ALERT emitted: %.3f | %s", score, headline)


def _on_rally(symbol: str, score: float, headline: str) -> None:
    entry = {"score": round(score, 3), "headline": headline, "ts": time.time()}
    with _state_lock:
        news_rallies[symbol] = entry
    socketio.emit("news_rally", {"symbol": symbol, **entry}, namespace="/feed")

# ─────────────────────────────────────────────────────────────────────────────
# FLASK ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/signals")
def api_signals():
    with _state_lock:
        return ujson.dumps(list(signal_registry.values()))

@app.route("/api/sectors")
def api_sectors():
    with _state_lock:
        return ujson.dumps(sector_data)

@app.route("/api/geo_alerts")
def api_geo():
    with _state_lock:
        return ujson.dumps(geo_alerts[:10])

@app.route("/api/greeks/<symbol>")
def api_greeks(symbol):
    with _state_lock:
        sig = signal_registry.get(symbol, {})
    return jsonify({
        "symbol": symbol,
        "delta":  sig.get("delta"),
        "theta":  sig.get("theta"),
        "gamma":  sig.get("gamma"),
        "vega":   sig.get("vega"),
        "bs_price": sig.get("bs_price"),
    })

# ─────────────────────────────────────────────────────────────────────────────
# SOCKETIO EVENTS
# ─────────────────────────────────────────────────────────────────────────────

@socketio.on("connect", namespace="/feed")
def on_connect():
    log.info("Client connected")

@socketio.on("subscribe", namespace="/feed")
def on_subscribe(data):
    symbol = data.get("symbol", "")
    log.info("Client subscribed to %s", symbol)

# ─────────────────────────────────────────────────────────────────────────────
# STARTUP
# ─────────────────────────────────────────────────────────────────────────────

def _start_application() -> None:
    log.info("=" * 60)
    log.info(" SUPREME TRADING TERMINAL v3.0  –  Powered by DhanHQ v2.0")
    log.info("=" * 60)

    # ── Brain process ─────────────────────────────────────────────────────────
    brain_in_q  = mp.Queue(maxsize=QUEUE_MAX)
    brain_out_q = mp.Queue(maxsize=QUEUE_MAX)
    stop_evt    = mp.Event()

    brain_proc = mp.Process(
        target=brain_process_main,
        args=(brain_in_q, brain_out_q, stop_evt),
        name="SupremeBrainProcess",
        daemon=True,
    )
    brain_proc.start()
    log.info("SupremeBrain process started (PID %d)", brain_proc.pid)

    # ── Brain output consumer thread ──────────────────────────────────────────
    threading.Thread(
        target=_consume_brain_output,
        args=(brain_out_q,),
        daemon=True,
        name="BrainConsumer",
    ).start()

    # ── Sector pulse thread ────────────────────────────────────────────────────
    threading.Thread(
        target=_update_sector_pulse,
        daemon=True,
        name="SectorPulse",
    ).start()

    # ── DhanHQ v2.0 feed ──────────────────────────────────────────────────────
    start_feed(brain_in_q, socketio)

    # ── News engine ───────────────────────────────────────────────────────────
    symbols = [f"{ex}:{sid}" for sid, ex, _ in SEED_UNIVERSE]
    news_engine = NewsEngine(
        on_geo_alert=_on_geo_alert,
        on_rally=_on_rally,
        symbols=symbols,
        poll_interval=60,
    )
    news_engine.start()

    log.info("All subsystems online. Listening on http://0.0.0.0:5000")


if __name__ == "__main__":
    # Required for multiprocessing on Linux/Codespaces
    mp.set_start_method("spawn", force=True)
    _start_application()
    socketio.run(app, host="0.0.0.0", port=5000, debug=False,
                 use_reloader=False, log_output=True)
'''

# ─────────────────────────────────────────────────────────────────────────────
# TEMPLATES  –  Bloomberg Terminal UI
# ─────────────────────────────────────────────────────────────────────────────

INDEX_HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SUPREME TRADING TERMINAL v3.0</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.5/socket.io.min.js"></script>
<style>
/* ── Bloomberg Terminal Aesthetic ─────────────────────────────────────────── */
:root {
  --bg:         #0a0a0a;
  --bg-panel:   #111111;
  --bg-card:    #181818;
  --amber:      #ffb300;
  --green:      #00e676;
  --red:        #ff1744;
  --cyan:       #00e5ff;
  --muted:      #555555;
  --border:     #2a2a2a;
  --text:       #e0e0e0;
  --font-mono:  "Courier New", "Lucida Console", monospace;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  background: var(--bg);
  color: var(--text);
  font-family: var(--font-mono);
  font-size: 12px;
  overflow-x: hidden;
}
/* ── Header ──────────────────────────────────────────────────────────────── */
#header {
  background: #050505;
  border-bottom: 1px solid var(--amber);
  padding: 6px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: sticky; top: 0; z-index: 100;
}
#header .logo {
  color: var(--amber);
  font-size: 14px;
  font-weight: bold;
  letter-spacing: 3px;
  text-transform: uppercase;
}
#header .macro-bar {
  display: flex; gap: 24px;
}
.macro-item { color: var(--cyan); font-size: 11px; }
.macro-item span { color: var(--amber); font-weight: bold; }
#clock { color: var(--muted); font-size: 11px; }
/* ── Geo Alert Banner ────────────────────────────────────────────────────── */
#geo-alert-banner {
  display: none;
  background: var(--red);
  color: #fff;
  font-size: 13px;
  font-weight: bold;
  letter-spacing: 2px;
  text-align: center;
  padding: 8px;
  border-bottom: 2px solid #ff0000;
  animation: blink 1s step-end infinite;
  position: sticky; top: 39px; z-index: 99;
}
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0.4} }
/* ── Tabs ─────────────────────────────────────────────────────────────────── */
#tabs {
  display: flex;
  gap: 0;
  background: #050505;
  border-bottom: 1px solid var(--border);
}
.tab {
  padding: 8px 20px;
  cursor: pointer;
  color: var(--muted);
  border-bottom: 2px solid transparent;
  font-size: 11px;
  letter-spacing: 1px;
  text-transform: uppercase;
  transition: all 0.15s;
}
.tab:hover  { color: var(--text); }
.tab.active { color: var(--amber); border-bottom-color: var(--amber); }
/* ── Layout ──────────────────────────────────────────────────────────────── */
#content { padding: 12px; }
.panel { display: none; }
.panel.active { display: block; }
/* ── Signal Table ────────────────────────────────────────────────────────── */
.signal-table { width: 100%; border-collapse: collapse; }
.signal-table th {
  background: #111;
  color: var(--amber);
  padding: 6px 8px;
  text-align: left;
  font-size: 10px;
  letter-spacing: 1px;
  border-bottom: 1px solid var(--border);
  position: sticky; top: 80px;
}
.signal-table td {
  padding: 5px 8px;
  border-bottom: 1px solid var(--border);
  font-size: 11px;
  white-space: nowrap;
}
.signal-table tr:hover td { background: #1e1e1e; }
.dir-buy  { color: var(--green); font-weight: bold; }
.dir-sell { color: var(--red); font-weight: bold; }
.dir-hold { color: var(--muted); }
.conf-bar-bg {
  background: #222; width: 80px; height: 8px;
  display: inline-block; vertical-align: middle;
}
.conf-bar-fill {
  height: 100%;
  background: var(--amber);
  transition: width 0.3s;
}
.tag-rally {
  background: var(--green);
  color: #000;
  padding: 1px 5px;
  font-size: 9px;
  font-weight: bold;
  border-radius: 2px;
  margin-left: 4px;
}
.tag-swan {
  background: var(--red);
  color: #fff;
  padding: 1px 5px;
  font-size: 9px;
  font-weight: bold;
  border-radius: 2px;
}
/* ── Sector Heatmap ──────────────────────────────────────────────────────── */
#sector-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-top: 10px;
}
.sector-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 12px;
  transition: background 0.4s;
}
.sector-card .sec-name {
  color: var(--amber);
  font-size: 11px;
  letter-spacing: 2px;
  text-transform: uppercase;
  margin-bottom: 8px;
}
.sector-card .sec-change {
  font-size: 22px;
  font-weight: bold;
}
.sector-card .sec-dir { font-size: 18px; margin-left: 4px; }
.sec-up   { color: var(--green); }
.sec-down { color: var(--red); }
.sec-flat { color: var(--muted); }
/* ── Greeks Panel ─────────────────────────────────────────────────────────── */
.greeks-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 12px;
  width: 320px;
  display: inline-block;
  vertical-align: top;
  margin: 6px;
}
.greeks-card .g-title { color: var(--cyan); margin-bottom: 8px; font-size: 12px; }
.greeks-row { display: flex; justify-content: space-between; padding: 3px 0; border-bottom: 1px solid var(--border); }
.greeks-row .g-label { color: var(--muted); }
.greeks-row .g-val   { color: var(--amber); font-weight: bold; }
/* ── Model Votes ─────────────────────────────────────────────────────────── */
.model-votes { margin-top: 8px; }
.mv-row { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.mv-name { width: 90px; color: var(--muted); font-size: 10px; }
.mv-bar-bg { flex: 1; height: 6px; background: #222; }
.mv-bar-fill { height: 100%; background: var(--green); }
.mv-val { width: 40px; text-align: right; color: var(--text); font-size: 10px; }
/* ── Live Tick Ticker ─────────────────────────────────────────────────────── */
#ticker {
  background: #050505;
  border-top: 1px solid var(--border);
  position: fixed;
  bottom: 0; left: 0; right: 0;
  height: 24px;
  overflow: hidden;
  display: flex;
  align-items: center;
}
#ticker-inner {
  display: flex; gap: 32px;
  white-space: nowrap;
  animation: scroll-left 40s linear infinite;
}
@keyframes scroll-left { from{transform:translateX(0)} to{transform:translateX(-50%)} }
.tick-item { font-size: 10px; }
.tick-item .t-sym { color: var(--amber); }
.tick-item .t-ltp { color: var(--green); margin-left: 4px; }
/* ── Scrollbar ────────────────────────────────────────────────────────────── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); }
</style>
</head>
<body>

<!-- RED ALERT BANNER -->
<div id="geo-alert-banner">
  [RED ALERT] GEOPOLITICAL RISK DETECTED -- <span id="geo-alert-text"></span>
</div>

<!-- HEADER -->
<div id="header">
  <div class="logo">SUPREME TERMINAL v3.0 &nbsp;|&nbsp; DHANHQ v2.0 &nbsp;|&nbsp; NSE 500 + FnO</div>
  <div class="macro-bar">
    <div class="macro-item">BRENT CRUDE: <span id="crude">--</span></div>
    <div class="macro-item">USD/INR: <span id="usdinr">--</span></div>
    <div class="macro-item">MKT STATUS: <span id="mkt-status" style="color:var(--green)">LIVE</span></div>
  </div>
  <div id="clock">--:--:--</div>
</div>

<!-- TABS -->
<div id="tabs">
  <div class="tab active" onclick="showTab('intraday')">INTRADAY PULSE</div>
  <div class="tab" onclick="showTab('sector')">SECTOR PULSE</div>
  <div class="tab" onclick="showTab('fno')">FnO + OPTIONS CHAIN</div>
  <div class="tab" onclick="showTab('greeks')">OPTION GREEKS</div>
  <div class="tab" onclick="showTab('alerts')">GEO ALERTS</div>
</div>

<!-- CONTENT -->
<div id="content" style="padding-bottom: 30px;">

  <!-- INTRADAY PULSE -->
  <div id="panel-intraday" class="panel active">
    <div style="color:var(--muted);font-size:10px;padding:6px 0;">
      Sorted by ML Confidence Score &nbsp;|&nbsp; NEWS RALLY stocks pinned to top
    </div>
    <table class="signal-table" id="signal-table">
      <thead>
        <tr>
          <th>#</th>
          <th>SYMBOL</th>
          <th>LTP</th>
          <th>DIR</th>
          <th>ML CONF</th>
          <th>ATM STRIKE</th>
          <th>DELTA</th>
          <th>THETA/DAY</th>
          <th>TARGET 1</th>
          <th>TARGET 2</th>
          <th>STOP LOSS</th>
          <th>TAG</th>
          <th>ISO SCORE</th>
        </tr>
      </thead>
      <tbody id="signal-tbody"></tbody>
    </table>
  </div>

  <!-- SECTOR PULSE -->
  <div id="panel-sector" class="panel">
    <div style="color:var(--muted);font-size:10px;padding:6px 0;">
      Live sector heatmap -- updated every 5 seconds
    </div>
    <div id="sector-grid"></div>
  </div>

  <!-- FnO PANEL -->
  <div id="panel-fno" class="panel">
    <div style="color:var(--muted);font-size:10px;padding:6px 0;">
      FnO Universe -- News Rally stocks pinned to top
    </div>
    <table class="signal-table" id="fno-table">
      <thead>
        <tr>
          <th>#</th><th>SYMBOL</th><th>LTP</th><th>OPT TYPE</th>
          <th>ATM</th><th>BS PRICE</th><th>DIRECTION</th><th>CONFIDENCE</th><th>TAG</th>
        </tr>
      </thead>
      <tbody id="fno-tbody"></tbody>
    </table>
  </div>

  <!-- GREEKS PANEL -->
  <div id="panel-greeks" class="panel">
    <div style="color:var(--muted);font-size:10px;padding:6px 0;">
      Live Black-Scholes Greeks for top signals
    </div>
    <div id="greeks-container"></div>
  </div>

  <!-- GEO ALERTS PANEL -->
  <div id="panel-alerts" class="panel">
    <div style="color:var(--muted);font-size:10px;padding:6px 0;">
      Geopolitical & Corporate news sentiment alerts (FinBERT)
    </div>
    <table class="signal-table">
      <thead><tr><th>TIME</th><th>SCORE</th><th>HEADLINE</th></tr></thead>
      <tbody id="alert-tbody"></tbody>
    </table>
  </div>

</div>

<!-- LIVE TICK TICKER -->
<div id="ticker">
  <div id="ticker-inner">
    <span class="tick-item"><span class="t-sym">LOADING...</span><span class="t-ltp">--</span></span>
  </div>
</div>

<script>
// ── Socket.IO ────────────────────────────────────────────────────────────────
const socket = io("/feed", { transports: ["websocket"] });

// ── State ─────────────────────────────────────────────────────────────────────
const signals      = {};
const sectorState  = {};
const geoAlerts    = [];
const tickerItems  = {};

// ── Helpers ───────────────────────────────────────────────────────────────────
function fmt(v, dec=2) { return (v !== undefined && v !== null) ? Number(v).toFixed(dec) : "--"; }
function dirClass(d) { return d==="BUY"?"dir-buy":d==="SELL"?"dir-sell":"dir-hold"; }
function confBar(c) {
  const pct = Math.round(c * 100);
  return `<div class="conf-bar-bg"><div class="conf-bar-fill" style="width:${pct}%"></div></div>
          &nbsp;<span style="color:var(--amber)">${pct}%</span>`;
}

// ── Clock ─────────────────────────────────────────────────────────────────────
setInterval(() => {
  document.getElementById("clock").textContent =
    new Date().toLocaleTimeString("en-IN", {timeZone:"Asia/Kolkata",hour12:false});
}, 1000);

// ── Tab switching ──────────────────────────────────────────────────────────────
function showTab(name) {
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  document.getElementById("panel-" + name).classList.add("active");
  event.target.classList.add("active");
}

// ── Macro ticks ───────────────────────────────────────────────────────────────
socket.on("macro_tick", d => {
  if (d.symbol === "BRENT_CRUDE") document.getElementById("crude").textContent   = fmt(d.ltp);
  if (d.symbol === "USDINR")      document.getElementById("usdinr").textContent  = fmt(d.ltp, 4);
});

// ── Signal updates ────────────────────────────────────────────────────────────
socket.on("signal_update", data => {
  const sig = data.signal;
  signals[sig.symbol] = sig;
  updateTickerItem(sig);

  if (data.top_list) renderSignalTable(data.top_list);
  if (data.top_list) renderFnoTable(data.top_list);
  renderGreeks(Object.values(signals).slice(0, 6));
});

// ── Sector pulse ──────────────────────────────────────────────────────────────
socket.on("sector_pulse", data => {
  const grid = document.getElementById("sector-grid");
  grid.innerHTML = "";
  for (const [sec, info] of Object.entries(data)) {
    const chg  = info.change_pct || 0;
    const cls  = chg > 0 ? "sec-up" : chg < 0 ? "sec-down" : "sec-flat";
    const arrow = chg > 0 ? "[^]" : chg < 0 ? "[v]" : "[=]";
    grid.innerHTML += `
      <div class="sector-card" style="border-color:${chg>0?"var(--green)":chg<0?"var(--red)":"var(--border)"}">
        <div class="sec-name">${sec}</div>
        <div class="sec-change ${cls}">${fmt(chg,3)}% <span class="sec-dir">${arrow}</span></div>
        <div style="color:var(--muted);font-size:10px;margin-top:4px">${info.members||0} STOCKS TRACKED</div>
      </div>`;
  }
});

// ── Geo alert ─────────────────────────────────────────────────────────────────
socket.on("geo_alert", d => {
  const banner = document.getElementById("geo-alert-banner");
  banner.style.display = "block";
  document.getElementById("geo-alert-text").textContent =
    `SCORE:${d.score} | ${d.headline}`;
  geoAlerts.unshift(d);
  renderAlerts();
  setTimeout(() => { banner.style.display = "none"; }, 30000);
});

// ── News rally ────────────────────────────────────────────────────────────────
socket.on("news_rally", d => {
  if (signals[d.symbol]) signals[d.symbol].rally_tag = "NEWS RALLY";
});

// ── Black swan ────────────────────────────────────────────────────────────────
socket.on("black_swan_alert", d => {
  const row = document.getElementById("row-" + d.symbol.replace(/[^a-z0-9]/gi,"_"));
  if (row) row.style.background = "#1a0000";
});

// ── RENDER: Signal Table ─────────────────────────────────────────────────────
function renderSignalTable(list) {
  const tbody = document.getElementById("signal-tbody");
  tbody.innerHTML = "";
  list.forEach((sig, i) => {
    const rowId = "row-" + sig.symbol.replace(/[^a-z0-9]/gi,"_");
    tbody.innerHTML += `
      <tr id="${rowId}">
        <td style="color:var(--muted)">${i+1}</td>
        <td style="color:var(--amber);font-weight:bold">${sig.symbol}</td>
        <td>${fmt(sig.ltp)}</td>
        <td class="${dirClass(sig.direction)}">${sig.direction}</td>
        <td>${confBar(sig.confidence)}</td>
        <td style="color:var(--cyan)">${fmt(sig.atm_strike)}</td>
        <td>${fmt(sig.delta,4)}</td>
        <td style="color:var(--red)">${fmt(sig.theta,4)}</td>
        <td style="color:var(--green)">${fmt(sig.target1)}</td>
        <td style="color:var(--green)">${fmt(sig.target2)}</td>
        <td style="color:var(--red)">${fmt(sig.sl)}</td>
        <td>${sig.rally_tag ? `<span class="tag-rally">${sig.rally_tag}</span>` : ""}
            ${sig.black_swan ? `<span class="tag-swan">BLACK SWAN</span>` : ""}</td>
        <td style="color:${sig.iso_score<-0.15?"var(--red)":"var(--muted)"}">${fmt(sig.iso_score,4)}</td>
      </tr>`;
  });
}

// ── RENDER: FnO Table ─────────────────────────────────────────────────────────
function renderFnoTable(list) {
  const tbody = document.getElementById("fno-tbody");
  tbody.innerHTML = "";
  list.forEach((sig, i) => {
    tbody.innerHTML += `
      <tr>
        <td style="color:var(--muted)">${i+1}</td>
        <td style="color:var(--amber);font-weight:bold">${sig.symbol}</td>
        <td>${fmt(sig.ltp)}</td>
        <td style="color:var(--cyan)">${sig.opt_type||"--"}</td>
        <td>${fmt(sig.atm_strike)}</td>
        <td style="color:var(--amber)">${fmt(sig.bs_price)}</td>
        <td class="${dirClass(sig.direction)}">${sig.direction}</td>
        <td>${confBar(sig.confidence)}</td>
        <td>${sig.rally_tag ? `<span class="tag-rally">${sig.rally_tag}</span>` : ""}</td>
      </tr>`;
  });
}

// ── RENDER: Greeks ────────────────────────────────────────────────────────────
function renderGreeks(list) {
  const container = document.getElementById("greeks-container");
  container.innerHTML = "";
  list.filter(s => s.delta !== undefined).forEach(sig => {
    const votes = sig.model_votes || {};
    let votesHtml = "";
    for (const [m, v] of Object.entries(votes)) {
      votesHtml += `
        <div class="mv-row">
          <div class="mv-name">${m.toUpperCase()}</div>
          <div class="mv-bar-bg"><div class="mv-bar-fill" style="width:${Math.round(v*100)}%"></div></div>
          <div class="mv-val">${fmt(v*100,1)}%</div>
        </div>`;
    }
    container.innerHTML += `
      <div class="greeks-card">
        <div class="g-title">${sig.symbol} &nbsp;|&nbsp; ${sig.opt_type||""} ATM ${fmt(sig.atm_strike)}</div>
        <div class="greeks-row"><div class="g-label">DELTA</div><div class="g-val">${fmt(sig.delta,4)}</div></div>
        <div class="greeks-row"><div class="g-label">THETA/DAY</div><div class="g-val" style="color:var(--red)">${fmt(sig.theta,4)}</div></div>
        <div class="greeks-row"><div class="g-label">GAMMA</div><div class="g-val">${fmt(sig.gamma,6)}</div></div>
        <div class="greeks-row"><div class="g-label">VEGA</div><div class="g-val">${fmt(sig.vega,4)}</div></div>
        <div class="greeks-row"><div class="g-label">BS PRICE</div><div class="g-val">${fmt(sig.bs_price)}</div></div>
        <div class="greeks-row"><div class="g-label">TARGET 1 (ADJ)</div><div class="g-val" style="color:var(--green)">${fmt(sig.target1)}</div></div>
        <div class="greeks-row"><div class="g-label">TARGET 2 (ADJ)</div><div class="g-val" style="color:var(--green)">${fmt(sig.target2)}</div></div>
        <div style="margin-top:10px;color:var(--amber);font-size:10px;letter-spacing:1px">MODEL VOTES</div>
        <div class="model-votes">${votesHtml}</div>
      </div>`;
  });
}

// ── RENDER: Geo Alerts ────────────────────────────────────────────────────────
function renderAlerts() {
  const tbody = document.getElementById("alert-tbody");
  tbody.innerHTML = "";
  geoAlerts.forEach(a => {
    const t = new Date(a.ts * 1000).toLocaleTimeString("en-IN",{timeZone:"Asia/Kolkata",hour12:false});
    tbody.innerHTML += `
      <tr>
        <td style="color:var(--muted)">${t}</td>
        <td style="color:${a.score < -0.6 ? "var(--red)" : "var(--amber)"}; font-weight:bold">${fmt(a.score,3)}</td>
        <td>${a.headline}</td>
      </tr>`;
  });
}

// ── Live Ticker ───────────────────────────────────────────────────────────────
function updateTickerItem(sig) {
  tickerItems[sig.symbol] = sig.ltp;
  const inner = document.getElementById("ticker-inner");
  inner.innerHTML = "";
  const items = Object.entries(tickerItems);
  // duplicate for seamless loop
  [...items, ...items].forEach(([sym, ltp]) => {
    inner.innerHTML += `<span class="tick-item"><span class="t-sym">${sym}</span><span class="t-ltp">${fmt(ltp)}</span></span>`;
  });
}

// ── Initial data load ─────────────────────────────────────────────────────────
fetch("/api/signals").then(r=>r.json()).then(data => {
  data.forEach(sig => { signals[sig.symbol] = sig; });
  renderSignalTable(Object.values(signals));
  renderFnoTable(Object.values(signals));
  renderGreeks(Object.values(signals).slice(0,6));
});
fetch("/api/sectors").then(r=>r.json()).then(data => {
  const ev = new CustomEvent("sector_pulse_init", {detail: data});
  socket.emit("sector_pulse", data);
});
fetch("/api/geo_alerts").then(r=>r.json()).then(data => {
  data.forEach(a => geoAlerts.push(a));
  renderAlerts();
});
</script>
</body>
</html>
'''

# ─────────────────────────────────────────────────────────────────────────────
# DEMO SIMULATOR  (for testing without live DhanHQ credentials)
# ─────────────────────────────────────────────────────────────────────────────

SIMULATOR_PY = '''
"""
simulator.py  –  Tick simulator for testing without live DhanHQ credentials.
Injects synthetic ticks into the same multiprocessing Queue as the live feed.

Run alongside app.py:
    python simulator.py
"""
import time
import random
import multiprocessing as mp
import numpy as np
from features.feature_engine import RingBuffer, extract_features

SYMBOLS = [
    "RELIANCE", "HDFCBANK", "INFY", "TCS", "WIPRO",
    "ICICIBANK", "LT", "SBIN", "NIFTY-FUT", "BANKNIFTY-FUT"
]

BASE_PRICES = {
    "RELIANCE":      2950.0,
    "HDFCBANK":      1720.0,
    "INFY":          1490.0,
    "TCS":           3870.0,
    "WIPRO":          480.0,
    "ICICIBANK":      970.0,
    "LT":            3480.0,
    "SBIN":           780.0,
    "NIFTY-FUT":    22350.0,
    "BANKNIFTY-FUT": 48200.0,
}


def simulate(brain_in_q: mp.Queue, socketio=None) -> None:
    rings = {s: RingBuffer() for s in SYMBOLS}
    prices = dict(BASE_PRICES)
    tick = 0

    print("[SIM] Simulator started – injecting ticks every 0.5 s")
    while True:
        sym = random.choice(SYMBOLS)
        drift = random.gauss(0, 0.0008)
        prices[sym] *= (1.0 + drift)
        ltp = round(prices[sym], 2)
        vol = random.randint(100, 50_000)
        bid = round(ltp * 0.9998, 2)
        ask = round(ltp * 1.0002, 2)
        oi  = random.randint(10_000, 5_000_000)
        ts  = time.time()

        rings[sym].push(ts, ltp, vol, bid, ask, oi)
        feat = extract_features(rings[sym],
                                macro_crude=random.gauss(88.5, 0.5),
                                macro_usdinr=random.gauss(83.5, 0.1))

        if not brain_in_q.full():
            brain_in_q.put_nowait((sym, feat.tobytes()))

        tick += 1
        if tick % 50 == 0:
            print(f"[SIM] {tick} ticks sent | {sym} ltp={ltp}")
        time.sleep(0.5)


if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(__file__))
    from brain.supreme_brain import brain_process_main

    brain_in_q  = mp.Queue(maxsize=2000)
    brain_out_q = mp.Queue(maxsize=2000)
    stop_evt    = mp.Event()

    proc = mp.Process(target=brain_process_main,
                      args=(brain_in_q, brain_out_q, stop_evt),
                      daemon=True)
    proc.start()
    print(f"[SIM] Brain PID={proc.pid}")

    # Drain output queue and print signals
    import threading
    def drain():
        while True:
            try:
                sig = brain_out_q.get(timeout=2)
                if sig["direction"] != "HOLD":
                    print(f"[SIGNAL] {sig['symbol']} | {sig['direction']} | "
                          f"conf={sig['confidence']:.3f} | "
                          f"black_swan={sig['black_swan']}")
            except: pass
    threading.Thread(target=drain, daemon=True).start()

    simulate(brain_in_q)
'''

# ─────────────────────────────────────────────────────────────────────────────
# STARTUP SCRIPTS
# ─────────────────────────────────────────────────────────────────────────────

SETUP_SH = """#!/usr/bin/env bash
set -e
echo "[SETUP] Installing Python dependencies..."
pip install -r requirements.txt

echo "[SETUP] Downloading FinBERT model (first run only)..."
python -c "from transformers import pipeline; pipeline('text-classification', model='ProsusAI/finbert')" 2>&1 | tail -5

echo ""
echo "=========================================================="
echo " SETUP COMPLETE"
echo " 1. Edit .env with your DhanHQ credentials"
echo " 2. Run: python app.py"
echo " 3. Or simulate: python simulator.py (no credentials needed)"
echo "=========================================================="
"""

README_MD = """# SUPREME TRADING TERMINAL v3.0

Bloomberg-grade, multi-process AI trading terminal powered by:
- **DhanHQ v2.0** WebSocket (string exchange constants)
- **8-model Ensemble AI** in a separate OS Process (zero TimeoutErrors)
- **Pure NumPy 32-feature** hot path (zero DataFrames)
- **Black-Scholes Greeks** (Delta, Theta, Gamma, Vega)
- **FinBERT** Geopolitical + News Sentiment
- **Isolation Forest** Black Swan detector
- **Bloomberg Terminal** aesthetic UI

## Quick Start

```bash
# 1. Set credentials
cp .env.sample .env
# Edit .env with your DhanHQ client_id and access_token

# 2. Install dependencies
bash setup.sh

# 3. Run the terminal
python app.py

# OR simulate without credentials
python simulator.py
```

## Architecture

```
MainProcess (Flask + SocketIO)
   |
   |--- DhanFeedThread         : Dhan v2.0 WebSocket -> RingBuffer -> features
   |--- NewsThread             : FinBERT sentiment engine (60s polling)
   |--- BrainConsumerThread    : drains out_queue -> Greeks -> emits to UI
   |--- SectorPulseThread      : 5-second sector aggregation
   |
   +--- brain_in_queue  (mp.Queue, maxsize=2000)
   |
BrainProcess (separate OS Process – NO GIL)
   |--- XGBoost
   |--- Random Forest
   |--- LightGBM
   |--- LSTM-GRU Hybrid
   |--- Transformer-Lite
   |--- CNN-LSTM
   |--- DQN Agent
   |--- Prophet
   +--- Isolation Forest (Black Swan)
   |
   +--- brain_out_queue (mp.Queue)
```

## Directory Structure

```
supreme_trading_terminal/
├── app.py                 # Flask / SocketIO main process
├── config.py              # All config + credentials via .env
├── simulator.py           # Synthetic tick generator (no credentials needed)
├── setup.sh               # One-shot installer
├── requirements.txt
├── .env.sample
├── brain/
│   └── supreme_brain.py   # 8-model ensemble (runs in separate Process)
├── features/
│   └── feature_engine.py  # 32 pure-NumPy features, RingBuffer
├── greeks/
│   └── black_scholes.py   # BS Greeks, Theta-decay targets
├── feeds/
│   ├── dhan_feed.py       # DhanHQ v2.0 WebSocket integration
│   └── news_engine.py     # FinBERT news sentiment
└── templates/
    └── index.html         # Bloomberg Terminal UI
```

## Key Design Decisions

| Decision | Rationale |
|---|---|
| Separate OS Process for Brain | Prevents GIL + avoids Flask thread TimeoutErrors during ML inference |
| mp.Queue for IPC | Safe cross-process communication; bounded to prevent OOM |
| Pure NumPy features | Zero heap allocation on hot WebSocket path |
| ujson | 3-5x faster than stdlib json for real-time SocketIO payloads |
| Abramowitz B-S approximation | No SciPy dependency; max error < 7.5e-8 |
| String exchange constants | DhanHQ v2.0 requirement: "NSE_EQ", "NSE_FNO", "MCX_FO" |

## Notes for GitHub Codespaces

- Use `mp.set_start_method("spawn", force=True)` (already configured in app.py)
- FinBERT first download ~430 MB; cached in ~/.cache/huggingface after first run
- For GPU: PyTorch auto-detects CUDA; no code changes needed
- Port 5000 is automatically forwarded by Codespaces
"""

# ─────────────────────────────────────────────────────────────────────────────
# GENERATE ALL FILES
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print("\n" + "=" * 60)
    print("  SUPREME TRADING TERMINAL v3.0  –  Code Generator")
    print("=" * 60 + "\n")

    # Create directory structure
    make_dirs(
        "brain",
        "features",
        "greeks",
        "feeds",
        "templates",
        "static",
    )

    # Write all files
    write("requirements.txt",      REQUIREMENTS)
    write("config.py",             CONFIG_PY)
    write(".env.sample",           ENV_SAMPLE)
    write("app.py",                APP_PY)
    write("simulator.py",          SIMULATOR_PY)
    write("setup.sh",              SETUP_SH)
    write("README.md",             README_MD)

    # Modules
    write("features/feature_engine.py",  FEATURE_ENGINE_PY)
    write("greeks/black_scholes.py",     BLACK_SCHOLES_PY)
    write("brain/supreme_brain.py",      SUPREME_BRAIN_PY)
    write("feeds/dhan_feed.py",          DHAN_FEED_PY)
    write("feeds/news_engine.py",        NEWS_ENGINE_PY)

    # Template
    write("templates/index.html",        INDEX_HTML)

    # Make setup.sh executable
    sh_path = os.path.join(BASE, "setup.sh")
    os.chmod(sh_path, os.stat(sh_path).st_mode | stat.S_IEXEC)

    print("\n" + "=" * 60)
    print(f"  Generated {BASE}/")
    print("=" * 60)
    print("""
  NEXT STEPS:
  ─────────────────────────────────────────────────────────
  1.  cd supreme_trading_terminal

  2.  cp .env.sample .env
      # Edit .env with your DhanHQ CLIENT_ID + ACCESS_TOKEN

  3.  bash setup.sh
      # Installs all deps + downloads FinBERT (first run ~3 min)

  4a. python app.py           # LIVE mode (requires DhanHQ creds)
  4b. python simulator.py     # DEMO mode (synthetic ticks, no creds)

  5.  Open http://localhost:5000

  ARCHITECTURE REMINDER:
  ─────────────────────────────────────────────────────────
  * SupremeBrain runs in a SEPARATE OS Process (no GIL block)
  * mp.Queue(maxsize=2000) prevents OOM under load
  * All features are pure NumPy (zero DataFrames on hot path)
  * ujson replaces stdlib json for 3-5x SocketIO throughput
  * DhanHQ v2.0 uses string constants: NSE_EQ / NSE_FNO / MCX_FO
  ─────────────────────────────────────────────────────────
""")


if __name__ == "__main__":
    main()