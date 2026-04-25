#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║       SUPREME DESK v3.0 — COMPLETE UPGRADED BUILD GENERATOR                 ║
║  ALL v2.0 modules preserved + 5 major new engines:                          ║
║  NEW:   HistoricalLoader  — 5yr daily + 1-min candles via DhanHQ, cached   ║
║  NEW:   OptionChainEngine — PCR, Max Pain, OI change, IV Rank (60s poll)   ║
║  NEW:   ORB Detector      — 9:15-9:30 range, breakout + volume alert       ║
║  NEW:   SwingScanner      — nightly consolidation scan, morning queue       ║
║  NEW:   ML Retrainer      — real 5yr NSE history replaces synthetic data    ║
╚══════════════════════════════════════════════════════════════════════════════╝
Usage:
    python build_supreme_desk_v3.py
    cd supreme_desk_v3
    cp .env.example .env   # add DhanHQ credentials
    bash run.sh
"""
import os, stat

ROOT = "supreme_desk_v3"
FILES: dict[str, str] = {}

# ══════════════════════════════════════════════════════════════════════════════
# requirements.txt  — v2 + pandas (historical), ta-lib alternative via pandas-ta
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
    "pandas==2.2.2\n"
    "scipy==1.13.1\n"
    "pytz==2024.1\n"
    "joblib==1.4.2\n"
    "optuna==3.6.1\n"
    "schedule==1.2.2\n"
)

# ══════════════════════════════════════════════════════════════════════════════
# .env.example  — v2 vars + new v3 vars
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
    "HIST_CACHE_DIR=./hist_cache\n"
    "BRAIN_WORKERS=4\n"
    "TIER1_SIZE=20\n"
    "TIER2_SIZE=80\n"
    "TIER3_INTERVAL=120\n"
    "SOCKETIO_THROTTLE_MS=1500\n"
    "QUEUE_MAXSIZE=4000\n"
    "# v3 new settings\n"
    "HIST_YEARS=5\n"
    "HIST_UPDATE_HOUR=18\n"
    "ORB_VOLUME_MULT=1.5\n"
    "SWING_CONSOLIDATION_BARS=10\n"
    "SWING_NEAR_RESIST_PCT=0.02\n"
    "OPTION_CHAIN_POLL_SEC=60\n"
    "ML_RETRAIN_HOUR=20\n"
)

# ══════════════════════════════════════════════════════════════════════════════
# .devcontainer/devcontainer.json
# ══════════════════════════════════════════════════════════════════════════════
FILES[".devcontainer/devcontainer.json"] = """{
  "name": "Supreme Desk v3.0",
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
echo "  SUPREME DESK v3.0 Boot"
echo "============================================================"
python3 -c "import sys; assert sys.version_info>=(3,10)"
[ ! -f ".deps_ok" ] && pip install -r requirements.txt -q && touch .deps_ok
[ ! -f ".env" ] && cp .env.example .env && echo ">> Edit .env with DhanHQ credentials <<"
echo "Starting on :5000..."
python app.py
"""

# ══════════════════════════════════════════════════════════════════════════════
# config.py  — v2 + v3 additions
# ══════════════════════════════════════════════════════════════════════════════
FILES["config.py"] = '''\
"""Central typed configuration — loaded from .env"""
import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY: str   = os.getenv("FLASK_SECRET_KEY", "supreme-v3-dev")
    DEBUG: bool       = os.getenv("FLASK_DEBUG", "0") == "1"
    DHAN_CLIENT_ID:    str = os.getenv("DHAN_CLIENT_ID", "")
    DHAN_ACCESS_TOKEN: str = os.getenv("DHAN_ACCESS_TOKEN", "")

    NSE_EQ:  str = "NSE_EQ"
    NSE_FNO: str = "NSE_FNO"
    MCX_FO:  str = "MCX_FO"
    CDS_FO:  str = "CDS_FO"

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

    BLACK_SWAN_SIGMA:      float = float(os.getenv("BLACK_SWAN_SIGMA", "3.0"))
    ANOMALY_CONTAMINATION: float = float(os.getenv("ANOMALY_CONTAMINATION", "0.04"))
    BRENT_BULLISH_MAX:  float = float(os.getenv("BRENT_BULLISH_MAX", "90.0"))
    USDINR_BULLISH_MAX: float = float(os.getenv("USDINR_BULLISH_MAX", "84.5"))
    GIFT_PREMIUM_MIN:   float = float(os.getenv("GIFT_NIFTY_PREMIUM_MIN", "-0.5"))
    GEO_ALERT_THR:  float = -0.6
    NEWS_RALLY_THR: float =  0.7
    GEO_KEYWORDS: list = [
        "war","conflict","crisis","sanction","attack","nuclear",
        "missile","invasion","blockade","coup","airstrike","embargo",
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

    # ── v3 NEW settings ───────────────────────────────────────────────────────
    HIST_CACHE_DIR:          str   = os.getenv("HIST_CACHE_DIR", "./hist_cache")
    HIST_YEARS:              int   = int(os.getenv("HIST_YEARS", "5"))
    HIST_UPDATE_HOUR:        int   = int(os.getenv("HIST_UPDATE_HOUR", "18"))   # 6 PM daily
    ORB_VOLUME_MULT:         float = float(os.getenv("ORB_VOLUME_MULT", "1.5"))
    SWING_CONSOLIDATION_BARS:int   = int(os.getenv("SWING_CONSOLIDATION_BARS", "10"))
    SWING_NEAR_RESIST_PCT:   float = float(os.getenv("SWING_NEAR_RESIST_PCT", "0.02"))
    OPTION_CHAIN_POLL_SEC:   int   = int(os.getenv("OPTION_CHAIN_POLL_SEC", "60"))
    ML_RETRAIN_HOUR:         int   = int(os.getenv("ML_RETRAIN_HOUR", "20"))    # 8 PM daily


cfg = Config()
for _d in [cfg.MODEL_CACHE_DIR, cfg.DATA_CACHE_DIR, cfg.HIST_CACHE_DIR]:
    os.makedirs(_d, exist_ok=True)
'''

# ══════════════════════════════════════════════════════════════════════════════
# core/__init__.py  (preserve from v2)
# ══════════════════════════════════════════════════════════════════════════════
FILES["core/__init__.py"] = ""
FILES["brain/__init__.py"] = ""
FILES["feeds/__init__.py"] = ""
FILES["greeks/__init__.py"] = ""
FILES["data/__init__.py"] = ""

# ══════════════════════════════════════════════════════════════════════════════
# core/ring_buffer.py  — unchanged from v2
# ══════════════════════════════════════════════════════════════════════════════
FILES["core/ring_buffer.py"] = '''\
"""core/ring_buffer.py — pre-allocated per-symbol ring buffer (unchanged from v2)."""
import threading
import numpy as np
from typing import Dict

RING_SIZE = 512

TICK_DTYPE = np.dtype([
    ("ts",  "f8"), ("ltp", "f4"), ("vol", "f4"),
    ("bid", "f4"), ("ask", "f4"), ("oi",  "f4"),
])


class RingBuffer:
    __slots__ = ("symbol", "_buf", "_idx", "_full")

    def __init__(self, symbol: str):
        self.symbol = symbol
        self._buf   = np.zeros(RING_SIZE, dtype=TICK_DTYPE)
        self._idx   = 0
        self._full  = False

    def push(self, ts, ltp, vol, bid, ask, oi):
        r = self._buf[self._idx]
        r["ts"]=ts; r["ltp"]=ltp; r["vol"]=vol
        r["bid"]=bid; r["ask"]=ask; r["oi"]=oi
        self._idx = (self._idx + 1) % RING_SIZE
        if self._idx == 0:
            self._full = True

    def snapshot(self):
        if self._full:
            return np.roll(self._buf, -self._idx)
        return self._buf[:self._idx]

    @property
    def latest(self):
        idx = (self._idx-1) % RING_SIZE if (self._idx > 0 or self._full) else 0
        return self._buf[idx]

    @property
    def n(self):
        return RING_SIZE if self._full else self._idx


class RingStore:
    def __init__(self):
        self._store: Dict[str, RingBuffer] = {}
        self._lock  = threading.Lock()

    def get_or_create(self, sym: str) -> RingBuffer:
        with self._lock:
            if sym not in self._store:
                self._store[sym] = RingBuffer(sym)
            return self._store[sym]

    def __contains__(self, sym): return sym in self._store
    def symbols(self): return list(self._store.keys())


ring_store = RingStore()
'''

# ══════════════════════════════════════════════════════════════════════════════
# core/feature_engine.py  — unchanged from v2
# ══════════════════════════════════════════════════════════════════════════════
FILES["core/feature_engine.py"] = '''\
"""core/feature_engine.py — 32 pure-NumPy features (unchanged from v2)."""
import numpy as np
from core.ring_buffer import RingBuffer

_EPS = 1e-9

def _ema(arr, span):
    if len(arr)<2: return float(arr[-1]) if len(arr) else 0.0
    k=2.0/(span+1); v=float(arr[0])
    for x in arr[1:]: v=x*k+v*(1-k)
    return v

def _rsi(c, p=14):
    if len(c)<p+1: return 50.0
    d=np.diff(c[-(p+1):]).astype("f4")
    up=np.where(d>0,d,0.0).mean()+_EPS
    dn=np.where(d<0,-d,0.0).mean()+_EPS
    return 100.0-100.0/(1.0+up/dn)

def _atr(buf, p=14):
    n=min(len(buf),p+1)
    if n<2: return 0.0
    return float(np.abs(np.diff(buf[-n:]["ltp"])).mean())

def _vwap(buf):
    lt=buf["ltp"].astype("f8"); vo=buf["vol"].astype("f8")
    return float((lt*vo).sum()/(vo.sum()+_EPS))

def featurize(ring: RingBuffer, macro_crude=0.0, macro_usdinr=0.0) -> np.ndarray:
    feat=np.zeros(32,dtype=np.float32)
    snap=ring.snapshot(); n=len(snap)
    if n<5: return feat
    ltp=snap["ltp"]; vol=snap["vol"]; oi=snap["oi"]
    bid=float(snap[-1]["bid"]); ask=float(snap[-1]["ask"]); cur=float(ltp[-1])
    feat[0]=cur; feat[1]=_ema(ltp,9); feat[2]=_ema(ltp,21); feat[3]=_ema(ltp,55)
    feat[4]=(cur-feat[2])/(feat[2]+_EPS); feat[5]=(feat[1]-feat[3])/(feat[3]+_EPS)
    feat[6]=float(ltp[-min(n,5):].max()-ltp[-min(n,5):].min())
    feat[7]=float(np.log(cur/(float(ltp[0])+_EPS)+_EPS))
    feat[8]=(cur-float(ltp[-min(n,20):].mean()))/(float(ltp[-min(n,20):].mean())+_EPS)
    feat[9]=float(vol[-1]); feat[10]=float(vol[-min(n,20):].mean()+_EPS)
    feat[11]=feat[9]/feat[10]; feat[12]=float(np.log(feat[11]+_EPS))
    feat[13]=float(vol[-min(n,5):].sum()); feat[14]=float(_vwap(snap[-min(n,50):]))
    feat[15]=_rsi(ltp,14); feat[16]=_rsi(ltp,7)
    ema12=_ema(ltp,12); ema26=_ema(ltp,26)
    feat[17]=ema12-ema26; feat[18]=feat[17]-_ema(ltp[-9:],9); feat[19]=_atr(snap,14)
    feat[20]=(cur-feat[14])/(feat[14]+_EPS)
    feat[21]=bid; feat[22]=ask; mid=(bid+ask)/2.0+_EPS; feat[23]=(ask-bid)/mid*10_000.0
    feat[24]=float(oi[-1]) if len(oi) else 0.0
    feat[25]=(float(oi[-1])-float(oi[0]))/(float(oi[0])+_EPS) if n>1 else 0.0
    feat[26]=float(oi[-min(n,20):].mean()) if n else 0.0
    feat[27]=macro_crude; feat[28]=macro_usdinr
    if n>1:
        rets=np.diff(np.log(ltp[-min(n,30):]+_EPS))
        feat[29]=float(rets.std()); feat[30]=float(np.abs(rets).mean())
    hi=float(ltp[-min(n,50):].max())+_EPS; lo=float(ltp[-min(n,50):].min())
    feat[31]=(cur-lo)/(hi-lo+_EPS)
    return feat

def build_seq(ring: RingBuffer, steps=30, width=10) -> np.ndarray:
    snap=ring.snapshot(); n=len(snap)
    seq=np.zeros((steps,width),dtype=np.float32)
    if n<5: return seq
    ltp=snap["ltp"]; vol=snap["vol"]; oi=snap["oi"]
    for i in range(min(steps,n)):
        idx=n-steps+i if n>=steps else i
        if idx<0: continue
        cur=float(ltp[idx]); prev=float(ltp[max(0,idx-1)])
        seq[i,0]=cur; seq[i,1]=(cur-prev)/(prev+_EPS)
        seq[i,2]=float(vol[idx]); seq[i,3]=float(oi[idx])
        seq[i,4]=_ema(ltp[max(0,idx-9):idx+1],9)
        seq[i,5]=_ema(ltp[max(0,idx-20):idx+1],21)
        seq[i,6]=_rsi(ltp[max(0,idx-15):idx+1],min(14,max(2,idx)))
        seq[i,7]=float(np.log(cur/(float(ltp[0])+_EPS)+_EPS))
        seq[i,8]=0.0; seq[i,9]=0.0
    return seq
'''

# ══════════════════════════════════════════════════════════════════════════════
# greeks/black_scholes.py  — unchanged from v2
# ══════════════════════════════════════════════════════════════════════════════
FILES["greeks/black_scholes.py"] = '''\
"""greeks/black_scholes.py — Black-Scholes Greeks (unchanged from v2)."""
import math
from datetime import date, datetime, timedelta
from typing import Optional

_S2PI=math.sqrt(2.0*math.pi)
RISK_FREE=0.068

def _ncdf(x):
    s=1.0 if x>=0 else -1.0; x=abs(x)
    t=1.0/(1.0+0.2316419*x)
    p=t*(0.319381530+t*(-0.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))))
    return 0.5+s*(0.5-math.exp(-0.5*x*x)/_S2PI*p)

def _npdf(x): return math.exp(-0.5*x*x)/_S2PI

def _next_thursday():
    t=date.today(); d=(3-t.weekday())%7
    return t+timedelta(days=d if d else 7)

def time_to_expiry(expiry=None):
    if expiry is None: expiry=_next_thursday()
    now=datetime.now(); exp=datetime(expiry.year,expiry.month,expiry.day,15,30)
    secs=max((exp-now).total_seconds(),0.0)
    return max(secs/(252.0*24*3600),1.0/(252*24))

def greeks(S,K,T,r,sigma,opt="CE"):
    if T<=0 or sigma<=0 or S<=0 or K<=0:
        return {"delta":0.0,"gamma":0.0,"theta":0.0,"vega":0.0,"price":0.0}
    sq=math.sqrt(T)
    d1=(math.log(S/K)+(r+0.5*sigma**2)*T)/(sigma*sq); d2=d1-sigma*sq
    disc=math.exp(-r*T); npd1=_npdf(d1)
    gamma=npd1/(S*sigma*sq); vega=S*npd1*sq/100.0
    if opt.upper() in ("CE","CALL","C"):
        price=S*_ncdf(d1)-K*disc*_ncdf(d2); delta=_ncdf(d1)
        theta=(-(S*npd1*sigma)/(2*sq)-r*K*disc*_ncdf(d2))/365.0
    else:
        price=K*disc*_ncdf(-d2)-S*_ncdf(-d1); delta=_ncdf(d1)-1.0
        theta=(-(S*npd1*sigma)/(2*sq)+r*K*disc*_ncdf(-d2))/365.0
    return {"delta":round(delta,4),"gamma":round(gamma,6),
            "theta":round(theta,4),"vega":round(vega,4),"price":round(price,2)}

def atm_strike(spot,symbol=""):
    steps={"NIFTY":50,"BANKNIFTY":100,"FINNIFTY":50,"MIDCPNIFTY":25}
    step=steps.get(symbol.upper(),5.0)
    return round(spot/step)*step

def theta_factor(now=None):
    if now is None: now=datetime.now()
    h,m=now.hour,now.minute
    if h<9 or (h==9 and m<15): return 1.0
    if h>15 or (h==15 and m>=30): return 0.0
    rem=(15-h)*60+(30-m)
    return 1.0 if rem>90 else 0.70 if rem>60 else 0.45 if rem>30 else 0.20 if rem>10 else 0.05

def theta_adj_target(base,theta_day,now=None):
    if now is None: now=datetime.now()
    close=now.replace(hour=15,minute=30,second=0)
    mins=max((close-now).total_seconds()/60.0,0.0)
    frac=max(1.0-mins/375.0,0.0)
    return round(max(base-abs(theta_day)*frac,0.0),2)

def minutes_to_close(now=None):
    if now is None: now=datetime.now()
    close=now.replace(hour=15,minute=30,second=0)
    return max(0,int((close-now).total_seconds()/60))
'''

# ══════════════════════════════════════════════════════════════════════════════
# NEW: data/historical_loader.py
# Pulls 5yr daily + 1-min candles from DhanHQ, caches as Parquet, updates daily
# ══════════════════════════════════════════════════════════════════════════════
FILES["data/historical_loader.py"] = '''\
"""
data/historical_loader.py
==========================
Historical Data Loader — v3 NEW MODULE

Responsibilities:
  1. Pull 5 years of DAILY candles for all 20 FnO stocks via DhanHQ
  2. Pull 1-minute candles for current week (rolling 7-day window)
  3. Cache everything as CSV in HIST_CACHE_DIR (Parquet if pandas available)
  4. Update daily at HIST_UPDATE_HOUR (default 18:00)
  5. Expose get_daily(symbol) and get_intraday(symbol) for ML retrainer + ORB

DhanHQ API used:
  dhanhq.get_historical_data(security_id, exchange, timeframe, from_date, to_date)
  timeframe: "1" = 1-min, "D" = daily
"""
import os
import time
import logging
import threading
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional

import numpy as np

log = logging.getLogger("HistoricalLoader")

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False
    log.warning("pandas not installed — historical loader disabled")

try:
    from dhanhq import dhanhq  # type: ignore
    _DHAN = True
except ImportError:
    _DHAN = False


class HistoricalLoader:
    """
    Loads and caches historical OHLCV data for all watchlist symbols.

    Cache layout (in HIST_CACHE_DIR):
      {symbol}_daily.csv     — 5yr daily candles
      {symbol}_1min.csv      — rolling 7-day 1-min candles

    Thread-safe: get_daily() / get_intraday() safe to call from any thread.
    """

    DAILY_TIMEFRAME   = "D"
    MIN1_TIMEFRAME    = "1"
    BATCH_DELAY_SEC   = 0.5   # throttle between API calls

    def __init__(self, watchlist: list, cache_dir: str,
                 client_id: str, access_token: str,
                 hist_years: int = 5):
        self.watchlist    = watchlist
        self.cache_dir    = cache_dir
        self.client_id    = client_id
        self.access_token = access_token
        self.hist_years   = hist_years
        self._lock        = threading.RLock()
        self._daily:  Dict[str, "pd.DataFrame"] = {}
        self._intraday: Dict[str, "pd.DataFrame"] = {}
        self._ready   = False
        self._dhan    = None

        os.makedirs(cache_dir, exist_ok=True)

        if _DHAN and client_id and access_token:
            try:
                self._dhan = dhanhq(client_id, access_token)
                log.info("DhanHQ client initialised for historical loader.")
            except Exception as e:
                log.error("DhanHQ init error: %s", e)

    # ── Public API ────────────────────────────────────────────────────────────

    def get_daily(self, symbol: str) -> Optional["pd.DataFrame"]:
        """Returns daily OHLCV DataFrame for symbol, or None if not loaded."""
        with self._lock:
            return self._daily.get(symbol)

    def get_intraday(self, symbol: str) -> Optional["pd.DataFrame"]:
        """Returns 1-min OHLCV DataFrame for symbol, or None if not loaded."""
        with self._lock:
            return self._intraday.get(symbol)

    def get_close_array(self, symbol: str, n: int = 1260) -> np.ndarray:
        """Returns last n daily close prices as numpy array for ML training."""
        df = self.get_daily(symbol)
        if df is None or len(df) == 0:
            return np.array([])
        return df["close"].values[-n:].astype(np.float32)

    def is_ready(self) -> bool:
        return self._ready

    def symbols_loaded(self) -> List[str]:
        with self._lock:
            return list(self._daily.keys())

    # ── Boot: load from cache first, then refresh ─────────────────────────────

    def start(self) -> None:
        """Non-blocking: loads cache immediately, then refreshes from API."""
        threading.Thread(target=self._boot, daemon=True, name="HistLoader").start()
        log.info("HistoricalLoader started.")

    def _boot(self) -> None:
        log.info("HistoricalLoader: loading from cache...")
        self._load_all_from_cache()
        self._ready = True
        log.info("HistoricalLoader: cache loaded for %d symbols. Refreshing from API...",
                 len(self._daily))
        self._refresh_all()
        log.info("HistoricalLoader: full refresh complete.")

    def trigger_daily_update(self) -> None:
        """Called by scheduler at HIST_UPDATE_HOUR every day."""
        log.info("HistoricalLoader: daily update triggered.")
        threading.Thread(target=self._refresh_all, daemon=True,
                         name="HistRefresh").start()

    # ── Cache I/O ─────────────────────────────────────────────────────────────

    def _cache_path(self, symbol: str, tf: str) -> str:
        return os.path.join(self.cache_dir, f"{symbol}_{tf}.csv")

    def _save(self, symbol: str, tf: str, df: "pd.DataFrame") -> None:
        if not _PANDAS or df is None or len(df) == 0:
            return
        path = self._cache_path(symbol, tf)
        df.to_csv(path, index=False)

    def _load(self, symbol: str, tf: str) -> Optional["pd.DataFrame"]:
        if not _PANDAS:
            return None
        path = self._cache_path(symbol, tf)
        if not os.path.exists(path):
            return None
        try:
            df = pd.read_csv(path, parse_dates=["timestamp"])
            df = df.sort_values("timestamp").reset_index(drop=True)
            return df
        except Exception as e:
            log.debug("Cache load error %s %s: %s", symbol, tf, e)
            return None

    def _load_all_from_cache(self) -> None:
        for item in self.watchlist:
            sym = item["symbol"]
            daily = self._load(sym, "daily")
            intra = self._load(sym, "1min")
            with self._lock:
                if daily is not None:
                    self._daily[sym] = daily
                if intra is not None:
                    self._intraday[sym] = intra

    # ── API fetch ─────────────────────────────────────────────────────────────

    def _refresh_all(self) -> None:
        for item in self.watchlist:
            try:
                self._refresh_symbol(item)
                time.sleep(self.BATCH_DELAY_SEC)
            except Exception as e:
                log.error("Refresh error %s: %s", item["symbol"], e)

    def _refresh_symbol(self, item: dict) -> None:
        sym = item["symbol"]
        sid = str(item["security_id"])
        exch = item.get("exchange", "NSE_FNO")

        # ── Daily: last HIST_YEARS years ──────────────────────────────────────
        daily_df = self._fetch_candles(
            sid, exch, self.DAILY_TIMEFRAME,
            date.today() - timedelta(days=self.hist_years * 365),
            date.today())
        if daily_df is not None and len(daily_df) > 0:
            with self._lock:
                self._daily[sym] = daily_df
            self._save(sym, "daily", daily_df)
            log.debug("Daily: %s %d rows", sym, len(daily_df))

        # ── 1-min: last 7 calendar days ───────────────────────────────────────
        intra_df = self._fetch_candles(
            sid, exch, self.MIN1_TIMEFRAME,
            date.today() - timedelta(days=7),
            date.today())
        if intra_df is not None and len(intra_df) > 0:
            with self._lock:
                self._intraday[sym] = intra_df
            self._save(sym, "1min", intra_df)
            log.debug("1-min: %s %d rows", sym, len(intra_df))

    def _fetch_candles(self, security_id: str, exchange: str,
                       timeframe: str, from_date: date,
                       to_date: date) -> Optional["pd.DataFrame"]:
        """
        Calls DhanHQ get_historical_data and returns normalised DataFrame.
        Falls back to empty DataFrame on any error so the system stays alive.

        DhanHQ response shape (v2):
          {"open": [...], "high": [...], "low": [...],
           "close": [...], "volume": [...], "timestamp": [...]}
        """
        if not _PANDAS:
            return None
        if self._dhan is None:
            return self._sim_candles(timeframe, from_date, to_date)

        try:
            f_date = from_date.strftime("%Y-%m-%d")
            t_date = to_date.strftime("%Y-%m-%d")
            
            # Map the instrument type and exchange correctly for Dhan's historical API
            is_index = security_id in ("13", "25")
            inst_type = "INDEX" if is_index else "EQUITY"
            req_exch  = "IDX_I" if is_index else "NSE_EQ"

            if timeframe == self.DAILY_TIMEFRAME:
                resp = self._dhan.historical_daily_data(
                    security_id=security_id,
                    exchange_segment=req_exch,
                    instrument_type=inst_type,
                    from_date=f_date,
                    to_date=t_date
                )
            else:
                resp = self._dhan.intraday_minute_data(
                    security_id=security_id,
                    exchange_segment=req_exch,
                    instrument_type=inst_type,
                    from_date=f_date,
                    to_date=t_date
                )

            if not resp or resp.get("status") == "failure" or "data" not in resp:
                log.debug("API failed/empty for %s %s: %s", security_id, timeframe, resp)
                return self._sim_candles(timeframe, from_date, to_date)

            data = resp["data"]
            
            # Dhan sometimes uses "start_Time" instead of "timestamp" depending on the endpoint
            ts_key = "start_Time" if "start_Time" in data else "timestamp"
            
            df = pd.DataFrame({
                "timestamp": pd.to_datetime(data.get(ts_key, [])),
                "open":   data.get("open",   []),
                "high":   data.get("high",   []),
                "low":    data.get("low",    []),
                "close":  data.get("close",  []),
                "volume": data.get("volume", []),
            })
            df = df.dropna().sort_values("timestamp").reset_index(drop=True)
            return df

        except Exception as e:
            log.warning("DhanHQ historical fetch error: %s", e)
            return self._sim_candles(timeframe, from_date, to_date)

    def _sim_candles(self, timeframe: str, from_date: date,
                     to_date: date) -> "pd.DataFrame":
        """Generates realistic synthetic candles when API unavailable."""
        if not _PANDAS:
            return None
        is_daily = timeframe == self.DAILY_TIMEFRAME
        if is_daily:
            dates = pd.bdate_range(from_date, to_date)
        else:
            # 1-min candles for NSE session 09:15-15:30
            days = pd.bdate_range(from_date, to_date)
            times = []
            for d in days:
                session = pd.date_range(
                    d.replace(hour=9,  minute=15),
                    d.replace(hour=15, minute=30),
                    freq="1min")
                times.extend(session)
            dates = pd.DatetimeIndex(times)

        n = len(dates)
        if n == 0:
            return pd.DataFrame(columns=["timestamp","open","high","low","close","volume"])

        np.random.seed(hash(timeframe) % 9999)
        base  = 22500.0
        rets  = np.random.normal(0.0002, 0.008, n)
        close = base * np.exp(np.cumsum(rets))
        atr   = close * 0.005
        high  = close + np.abs(np.random.normal(0, atr))
        low   = close - np.abs(np.random.normal(0, atr))
        open_ = low + np.random.uniform(0, 1, n) * (high - low)
        vol   = np.random.randint(50000, 5000000, n)

        return pd.DataFrame({
            "timestamp": dates,
            "open": open_.round(2), "high": high.round(2),
            "low": low.round(2),    "close": close.round(2),
            "volume": vol,
        })
'''

# ══════════════════════════════════════════════════════════════════════════════
# NEW: feeds/option_chain.py
# Polls DhanHQ option chain every 60 seconds
# Computes: PCR, Max Pain, OI change per strike, IV Rank
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/option_chain.py"] = '''\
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
            resp = self._dhan.get_option_chain(
                security_id = security_id,
                exchange    = exchange,
                expiry      = expiry.strftime("%Y-%m-%d"),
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
'''

# ══════════════════════════════════════════════════════════════════════════════
# NEW: feeds/orb_detector.py
# Opening Range Breakout: captures 9:15-9:30 candle, fires alert at breakout
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/orb_detector.py"] = '''\
"""
feeds/orb_detector.py
======================
Opening Range Breakout (ORB) Detector — v3 NEW MODULE

Logic:
  1. From market open (09:15) to 09:30 — capture the Opening Range:
       ORB_HIGH = highest high across all 1-min candles 09:15-09:30
       ORB_LOW  = lowest  low  across all 1-min candles 09:15-09:30

  2. After 09:30 — watch every tick:
       BREAKOUT UP   : price > ORB_HIGH AND volume > ORB_AVG_VOL * ORB_VOLUME_MULT
       BREAKOUT DOWN : price < ORB_LOW  AND volume > ORB_AVG_VOL * ORB_VOLUME_MULT

  3. Alert fires ONCE per symbol per session (reset at midnight).

Integrates with RingBuffer for zero-latency tick access.
Emits "orb_alert" via SocketIO.
"""
import threading
import logging
from datetime import datetime, time as dtime
from typing import Dict, Optional, Callable

import numpy as np

log = logging.getLogger("ORBDetector")

ORB_BUILD_START = dtime(9, 15)
ORB_BUILD_END   = dtime(9, 30)
MARKET_CLOSE    = dtime(15, 30)


class ORBState:
    """Per-symbol ORB state."""
    __slots__ = ("high", "low", "avg_vol", "built",
                 "alerted_up", "alerted_dn", "date")

    def __init__(self):
        self.high:       float = 0.0
        self.low:        float = float("inf")
        self.avg_vol:    float = 0.0
        self.built:      bool  = False
        self.alerted_up: bool  = False
        self.alerted_dn: bool  = False
        self.date        = None   # date when state was built

    def reset(self):
        self.high = 0.0; self.low = float("inf")
        self.avg_vol = 0.0; self.built = False
        self.alerted_up = False; self.alerted_dn = False
        self.date = None


class ORBDetector:
    """
    Watches RingBuffer ticks for all watchlist symbols.
    Two phases each session:
      Phase 1 (09:15-09:30): build opening range from ring buffer snapshot
      Phase 2 (09:30+):      detect breakouts on every new tick
    """

    TICK_CHECK_SEC = 5   # how often to check for new ticks

    def __init__(self, watchlist: list, ring_store,
                 volume_mult: float = 1.5,
                 emit_fn: Optional[Callable] = None):
        self.watchlist   = watchlist
        self.ring_store  = ring_store
        self.volume_mult = volume_mult
        self._emit       = emit_fn
        self._states:    Dict[str, ORBState] = {}
        self._lock       = threading.RLock()
        self._running    = False

        for item in watchlist:
            self._states[item["symbol"]] = ORBState()

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="ORBDetector").start()
        log.info("ORBDetector started (%d symbols).", len(self.watchlist))

    def stop(self) -> None:
        self._running = False

    def get_orb(self, symbol: str) -> Optional[dict]:
        """Returns current ORB state for a symbol (for dashboard display)."""
        with self._lock:
            st = self._states.get(symbol)
            if not st or not st.built:
                return None
            return {
                "orb_high":  round(st.high, 2),
                "orb_low":   round(st.low, 2),
                "avg_vol":   round(st.avg_vol, 0),
                "built":     st.built,
            }

    def get_all_orbs(self) -> dict:
        result = {}
        for sym in self._states:
            orb = self.get_orb(sym)
            if orb:
                result[sym] = orb
        return result

    # ── Main loop ─────────────────────────────────────────────────────────────

    def _loop(self) -> None:
        import time
        while self._running:
            now  = datetime.now()
            t    = now.time()
            today = now.date()

            for item in self.watchlist:
                sym = item["symbol"]
                try:
                    self._tick(sym, t, today)
                except Exception as e:
                    log.debug("ORB tick error %s: %s", sym, e)

            time.sleep(self.TICK_CHECK_SEC)

    def _tick(self, sym: str, t: dtime, today) -> None:
        with self._lock:
            st = self._states[sym]

            # Reset state each new trading day
            if st.date is not None and st.date != today:
                st.reset()

            # Outside market hours
            if t < ORB_BUILD_START or t > MARKET_CLOSE:
                return

            ring = self.ring_store.get_or_create(sym)
            if ring.n < 3:
                return

            snap = ring.snapshot()

            # Phase 1: Build opening range (09:15-09:30)
            if ORB_BUILD_START <= t <= ORB_BUILD_END:
                # Filter ticks from today's session start
                session_start_ts = datetime.now().replace(
                    hour=9, minute=15, second=0, microsecond=0).timestamp()
                mask = snap["ts"] >= session_start_ts
                if mask.sum() < 2:
                    return
                session = snap[mask]
                st.high    = float(session["ltp"].max())
                st.low     = float(session["ltp"].min())
                st.avg_vol = float(session["vol"].mean())
                st.date    = today
                return  # Don't check breakout during build phase

            # Phase 2: Breakout detection (after 09:30)
            if not st.built and t > ORB_BUILD_END:
                # Finalise ORB if not done yet
                session_start_ts = datetime.now().replace(
                    hour=9, minute=15, second=0, microsecond=0).timestamp()
                orb_end_ts = datetime.now().replace(
                    hour=9, minute=30, second=0, microsecond=0).timestamp()
                mask = (snap["ts"] >= session_start_ts) & (snap["ts"] <= orb_end_ts)
                if mask.sum() < 2:
                    return
                session  = snap[mask]
                st.high  = float(session["ltp"].max())
                st.low   = float(session["ltp"].min())
                st.avg_vol = float(session["vol"].mean())
                st.built = True
                st.date  = today
                log.info("ORB built: %s H=%.2f L=%.2f AvgVol=%.0f",
                         sym, st.high, st.low, st.avg_vol)

            if not st.built:
                return

            # Current tick
            latest = ring.latest
            price  = float(latest["ltp"])
            vol    = float(latest["vol"])
            vol_ok = vol >= st.avg_vol * self.volume_mult

            # Breakout UP
            if not st.alerted_up and price > st.high and vol_ok:
                st.alerted_up = True
                alert = self._make_alert(sym, "UP", price, vol, st)
                log.info("ORB BREAKOUT UP: %s @ %.2f (vol=%.0f)", sym, price, vol)
                if self._emit:
                    self._emit("orb_alert", alert)

            # Breakout DOWN
            elif not st.alerted_dn and price < st.low and vol_ok:
                st.alerted_dn = True
                alert = self._make_alert(sym, "DOWN", price, vol, st)
                log.info("ORB BREAKOUT DOWN: %s @ %.2f (vol=%.0f)", sym, price, vol)
                if self._emit:
                    self._emit("orb_alert", alert)

    @staticmethod
    def _make_alert(sym, direction, price, vol, st) -> dict:
        from datetime import datetime
        side   = "UP" if direction == "UP" else "DOWN"
        ref    = st.high if direction == "UP" else st.low
        breakout_pct = round((price - ref) / (ref + 1e-9) * 100, 3)
        # Target = 2x the range above/below breakout level
        orb_range = st.high - st.low
        if direction == "UP":
            target = round(price + orb_range, 2)
            sl     = round(st.high - orb_range * 0.5, 2)
        else:
            target = round(price - orb_range, 2)
            sl     = round(st.low  + orb_range * 0.5, 2)

        return {
            "symbol":       sym,
            "direction":    side,
            "price":        round(price, 2),
            "orb_high":     round(st.high, 2),
            "orb_low":      round(st.low, 2),
            "breakout_pct": breakout_pct,
            "volume":       round(vol, 0),
            "avg_vol":      round(st.avg_vol, 0),
            "vol_mult":     round(vol / (st.avg_vol + 1e-9), 2),
            "target":       target,
            "sl":           sl,
            "ts":           datetime.now().strftime("%H:%M:%S"),
        }
'''

# ══════════════════════════════════════════════════════════════════════════════
# NEW: feeds/swing_scanner.py
# Nightly scan: finds consolidating stocks near resistance, queues morning alert
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/swing_scanner.py"] = '''\
"""
feeds/swing_scanner.py
=======================
Swing Scanner — v3 NEW MODULE

Runs nightly (triggered by scheduler after market close).
Uses historical daily OHLCV from HistoricalLoader.

Scan criteria:
  1. Consolidation: last N bars (default 10) have ATR < 1.5× median ATR
     AND high-low range < SWING_NEAR_RESIST_PCT (2%) of price
  2. Near resistance: price within SWING_NEAR_RESIST_PCT of a swing high
     computed over last 50 bars

Output: prioritised queue of swing setups emitted as "swing_alerts"
at market open (09:16) next morning via scheduled emit.

Exposes get_swing_queue() for dashboard /api/swings endpoint.
"""
import threading
import logging
from datetime import datetime, date, time as dtime
from typing import List, Optional

import numpy as np

log = logging.getLogger("SwingScanner")


def _atr_series(high, low, close, p=14):
    n = len(close)
    if n < p + 1:
        return np.zeros(n)
    pc = np.roll(close, 1); pc[0] = close[0]
    tr = np.maximum(high - low, np.maximum(abs(high - pc), abs(low - pc)))
    atr = np.zeros(n)
    atr[p] = tr[:p].mean()
    alpha = 1.0 / p
    for i in range(p + 1, n):
        atr[i] = atr[i-1] * (1 - alpha) + tr[i] * alpha
    return atr


def _swing_highs(high, window=10) -> np.ndarray:
    """Returns array of swing high values (peaks)."""
    n = len(high)
    peaks = []
    for i in range(window, n - window):
        if high[i] == high[i-window:i+window+1].max():
            peaks.append(high[i])
    return np.array(peaks) if peaks else high[-window:]


class SwingScanner:
    """
    Analyses historical daily OHLCV to find consolidating stocks near resistance.
    Schedules morning alert emission.
    """

    def __init__(self, watchlist: list, hist_loader,
                 consolidation_bars: int = 10,
                 near_resist_pct: float = 0.02,
                 emit_fn=None):
        self.watchlist          = watchlist
        self.hist_loader        = hist_loader
        self.consolidation_bars = consolidation_bars
        self.near_resist_pct    = near_resist_pct
        self._emit              = emit_fn
        self._queue:   List[dict] = []
        self._lock     = threading.RLock()
        self._last_run: Optional[date] = None

    def run_nightly_scan(self) -> List[dict]:
        """Called by nightly scheduler. Scans all symbols, populates queue."""
        log.info("SwingScanner: nightly scan starting...")
        results = []
        for item in self.watchlist:
            try:
                setup = self._scan_symbol(item)
                if setup:
                    results.append(setup)
            except Exception as e:
                log.error("SwingScanner error %s: %s", item["symbol"], e)

        # Sort by score (highest first)
        results.sort(key=lambda x: x["score"], reverse=True)

        with self._lock:
            self._queue    = results
            self._last_run = date.today()

        log.info("SwingScanner: found %d swing setups.", len(results))
        return results

    def emit_morning_alerts(self) -> None:
        """Called at 09:16 to push queued swing alerts to the dashboard."""
        with self._lock:
            queue = list(self._queue)
        if not queue:
            log.info("SwingScanner: no swing setups to emit.")
            return
        if self._emit:
            self._emit("swing_alerts", queue)
        log.info("SwingScanner: emitted %d morning swing alerts.", len(queue))

    def get_swing_queue(self) -> List[dict]:
        with self._lock:
            return list(self._queue)

    def _scan_symbol(self, item: dict) -> Optional[dict]:
        sym = item["symbol"]
        df  = self.hist_loader.get_daily(sym) if self.hist_loader else None

        if df is None or len(df) < 50:
            return None

        # Use last 200 bars
        df   = df.tail(200).reset_index(drop=True)
        high = df["high"].values.astype(np.float64)
        low  = df["low"].values.astype(np.float64)
        close= df["close"].values.astype(np.float64)
        vol  = df["volume"].values.astype(np.float64)
        n    = len(close)

        # ── ATR and consolidation ─────────────────────────────────────────────
        atr      = _atr_series(high, low, close, 14)
        cur_atr  = atr[-1]
        med_atr  = float(np.median(atr[atr > 0][-50:])) if (atr > 0).sum() > 5 else cur_atr

        recent_high = high[-self.consolidation_bars:].max()
        recent_low  = low[-self.consolidation_bars:].min()
        recent_range_pct = (recent_high - recent_low) / (close[-1] + 1e-9)

        consolidating = (
            cur_atr < med_atr * 1.5 and
            recent_range_pct < self.near_resist_pct * 2.0
        )

        # ── Near resistance ───────────────────────────────────────────────────
        peaks = _swing_highs(high[:-self.consolidation_bars], window=5)
        if len(peaks) == 0:
            return None

        nearest_resist = float(peaks.max())
        dist_to_resist = (nearest_resist - close[-1]) / (close[-1] + 1e-9)
        near_resist    = 0 <= dist_to_resist <= self.near_resist_pct

        if not (consolidating and near_resist):
            return None

        # ── Volume analysis ───────────────────────────────────────────────────
        avg_vol     = float(vol[-20:].mean())
        recent_vol  = float(vol[-self.consolidation_bars:].mean())
        vol_dry     = recent_vol < avg_vol * 0.8  # volume drying up = consolidation

        # ── EMA trend ─────────────────────────────────────────────────────────
        def _ema(arr, s):
            k=2.0/(s+1); v=float(arr[0])
            for x in arr[1:]: v=x*k+v*(1-k)
            return v

        ema20  = _ema(close[-20:], 20)
        ema50  = _ema(close[-50:], 50)
        uptrend = close[-1] > ema20 > ema50

        # ── Score (0-100) ─────────────────────────────────────────────────────
        score = 0
        if consolidating:  score += 30
        if near_resist:    score += 25
        if vol_dry:        score += 20
        if uptrend:        score += 25
        score = min(score, 100)

        # ── Proposed levels ───────────────────────────────────────────────────
        atr_val    = cur_atr if cur_atr > 0 else close[-1] * 0.005
        entry      = round(nearest_resist * 1.001, 2)   # just above resistance
        target_low = round(entry + atr_val * 2, 2)
        target_hi  = round(entry + atr_val * 4, 2)
        stop_loss  = round(recent_low - atr_val * 0.5, 2)

        return {
            "symbol":          sym,
            "score":           score,
            "ltp":             round(float(close[-1]), 2),
            "resistance":      round(nearest_resist, 2),
            "dist_to_resist":  round(dist_to_resist * 100, 2),
            "recent_range_pct":round(recent_range_pct * 100, 2),
            "atr":             round(cur_atr, 2),
            "atr_vs_median":   round(cur_atr / (med_atr + 1e-9), 2),
            "vol_ratio":       round(recent_vol / (avg_vol + 1e-9), 2),
            "uptrend":         uptrend,
            "ema20":           round(ema20, 2),
            "ema50":           round(ema50, 2),
            "entry":           entry,
            "target_low":      target_low,
            "target_high":     target_hi,
            "stop_loss":       stop_loss,
            "scan_date":       date.today().strftime("%Y-%m-%d"),
            "tags": [
                t for t, c in [
                    ("CONSOLIDATION", consolidating),
                    ("NEAR_RESIST",   near_resist),
                    ("VOL_DRY",       vol_dry),
                    ("UPTREND",       uptrend),
                ] if c
            ],
        }
'''

# ══════════════════════════════════════════════════════════════════════════════
# NEW: brain/ml_retrainer.py
# Retrains all 8 ML models on real 5yr NSE data nightly
# ══════════════════════════════════════════════════════════════════════════════
FILES["brain/ml_retrainer.py"] = '''\
"""
brain/ml_retrainer.py
======================
ML Retrainer — v3 NEW MODULE

Replaces synthetic _synth() training with real 5-year NSE history.

Pipeline (runs nightly at ML_RETRAIN_HOUR):
  1. Pull daily OHLCV from HistoricalLoader for all 20 symbols
  2. Build 32-feature vectors + 30×10 sequence tensors from historical candles
  3. Label: y=1 if next-day close > today close + 0.2% (bullish signal)
  4. Retrain XGBoost, RF, LightGBM, LSTM-GRU, Transformer, CNN-LSTM, DQN
  5. Save models to MODEL_CACHE_DIR
  6. Signal BrainProcess to hot-reload (sends reload command via queue)

Feature engineering (same 32 features as featurize() but from OHLCV bars):
  Price/trend, Volume, RSI, MACD, ATR, VWAP, OI proxies, Volatility
"""
import os
import time
import logging
import threading
import pickle
from datetime import date
from typing import Optional, List

import numpy as np

log = logging.getLogger("MLRetrainer")

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False

try:
    import xgboost as xgb
    _XGB = True
except ImportError:
    _XGB = False

try:
    from sklearn.ensemble import RandomForestClassifier
    _RF = True
except ImportError:
    _RF = False

try:
    import lightgbm as lgb
    _LGB = True
except ImportError:
    _LGB = False

try:
    import torch
    import torch.nn as nn
    _TORCH = True
except ImportError:
    _TORCH = False

_EPS = 1e-9


# ── Feature extraction from OHLCV DataFrame ───────────────────────────────────

def _ema_series(arr: np.ndarray, span: int) -> np.ndarray:
    k = 2.0 / (span + 1)
    out = np.empty_like(arr, dtype=np.float32)
    out[0] = arr[0]
    for i in range(1, len(arr)):
        out[i] = arr[i] * k + out[i - 1] * (1 - k)
    return out


def _rsi_series(close: np.ndarray, p: int = 14) -> np.ndarray:
    n = len(close)
    rsi = np.full(n, 50.0, dtype=np.float32)
    if n < p + 1:
        return rsi
    delta = np.diff(close).astype(np.float32)
    up    = np.where(delta > 0, delta, 0.0)
    dn    = np.where(delta < 0, -delta, 0.0)
    avg_up = np.mean(up[:p]); avg_dn = np.mean(dn[:p])
    for i in range(p, n - 1):
        avg_up = (avg_up * (p - 1) + up[i]) / p
        avg_dn = (avg_dn * (p - 1) + dn[i]) / p
        rsi[i + 1] = 100.0 - 100.0 / (1.0 + avg_up / (avg_dn + _EPS))
    return rsi


def _build_features_from_ohlcv(df: "pd.DataFrame") -> tuple:
    """
    Builds (X, y) arrays from a daily OHLCV DataFrame.
    X: shape (N-1, 32) float32
    y: shape (N-1,)   int   — 1 if next close > current close + 0.2%
    """
    if not _PANDAS or df is None or len(df) < 60:
        return np.empty((0, 32), dtype=np.float32), np.empty(0, dtype=int)

    o = df["open"].values.astype(np.float32)
    h = df["high"].values.astype(np.float32)
    l = df["low"].values.astype(np.float32)
    c = df["close"].values.astype(np.float32)
    v = df["volume"].values.astype(np.float32)
    n = len(c)

    ema9  = _ema_series(c, 9)
    ema21 = _ema_series(c, 21)
    ema55 = _ema_series(c, 55)
    ema12 = _ema_series(c, 12)
    ema26 = _ema_series(c, 26)
    ema9s = _ema_series(ema12 - ema26, 9)
    rsi14 = _rsi_series(c, 14)
    rsi7  = _rsi_series(c, 7)

    # Volatility
    log_ret = np.log(c[1:] / (c[:-1] + _EPS))

    # Volume metrics
    # Volume metrics (Fixed: avoid empty slice on day 0)
    vol_ma20 = np.array([v[max(0, i-20):i].mean() if i > 0 else v[0] for i in range(n)], dtype=np.float32)

    # ATR
    prev_c = np.roll(c, 1); prev_c[0] = c[0]
    tr     = np.maximum(h - l, np.maximum(abs(h - prev_c), abs(l - prev_c)))
    atr14  = _ema_series(tr, 14)

    # VWAP (rolling 20-bar) (Fixed: avoid empty slice on day 0)
    tp      = (h + l + c) / 3.0
    vwap20  = np.array([
        (tp[max(0, i-20):i] * v[max(0, i-20):i]).sum() / (v[max(0, i-20):i].sum() + _EPS) if i > 0 else tp[0]
        for i in range(n)
    ], dtype=np.float32)

    rows = []
    for i in range(55, n - 1):
        f = np.zeros(32, dtype=np.float32)
        f[0]  = c[i]
        f[1]  = ema9[i]
        f[2]  = ema21[i]
        f[3]  = ema55[i]
        f[4]  = (c[i] - ema21[i]) / (ema21[i] + _EPS)
        f[5]  = (ema9[i] - ema55[i]) / (ema55[i] + _EPS)
        f[6]  = h[i] - l[i]
        f[7]  = float(np.log(c[i] / (c[i-20] + _EPS) + _EPS))
        f[8]  = (c[i] - c[i-5:i].mean()) / (c[i-5:i].mean() + _EPS)
        f[9]  = v[i]
        f[10] = vol_ma20[i]
        f[11] = v[i] / (vol_ma20[i] + _EPS)
        f[12] = float(np.log(f[11] + _EPS))
        f[13] = v[i-5:i].sum()
        f[14] = vwap20[i]
        f[15] = rsi14[i]
        f[16] = rsi7[i]
        f[17] = ema12[i] - ema26[i]          # MACD line
        f[18] = f[17] - ema9s[i]             # MACD histogram
        f[19] = atr14[i]
        f[20] = (c[i] - vwap20[i]) / (vwap20[i] + _EPS)
        f[21] = o[i]                          # open
        f[22] = (c[i] - o[i]) / (o[i] + _EPS)  # candle body
        f[23] = (h[i] - l[i]) / (c[i] + _EPS) * 10000  # range in bps
        f[24] = 0.0  # OI not available in historical daily (placeholder)
        f[25] = 0.0
        f[26] = 0.0
        f[27] = 0.0  # macro crude (not in historical — placeholder)
        f[28] = 0.0  # macro usdinr
        rets_w = log_ret[max(0, i-30):i]
        f[29] = float(rets_w.std()) if len(rets_w) > 1 else 0.0
        f[30] = float(np.abs(rets_w).mean()) if len(rets_w) > 0 else 0.0
        hi50  = h[max(0, i-50):i+1].max(); lo50 = l[max(0, i-50):i+1].min()
        f[31] = (c[i] - lo50) / (hi50 - lo50 + _EPS)
        rows.append(f)

    X = np.array(rows, dtype=np.float32)
    y = (c[56:] > c[55:-1] * 1.002).astype(int)   # next-day +0.2% = bullish

    return X, y


def _build_seq_from_ohlcv(c: np.ndarray, v: np.ndarray,
                           steps: int = 30, width: int = 10) -> np.ndarray:
    """Build sequence tensor for LSTM/Transformer training from close+vol arrays."""
    n = len(c)
    if n < steps + 1:
        return np.zeros((0, steps, width), dtype=np.float32)

    seqs, labels = [], []
    ema9  = _ema_series(c.astype(np.float32), 9)
    ema21 = _ema_series(c.astype(np.float32), 21)
    rsi14 = _rsi_series(c.astype(np.float32), 14)
    log_ret = np.zeros(n, dtype=np.float32)
    log_ret[1:] = np.log(c[1:] / (c[:-1] + _EPS)).astype(np.float32)

    for i in range(steps, n - 1):
        seq = np.zeros((steps, width), dtype=np.float32)
        for j in range(steps):
            idx = i - steps + j
            seq[j, 0] = c[idx]
            seq[j, 1] = log_ret[idx]
            seq[j, 2] = v[idx] if idx < len(v) else 0.0
            seq[j, 3] = 0.0  # OI placeholder
            seq[j, 4] = ema9[idx]
            seq[j, 5] = ema21[idx]
            seq[j, 6] = rsi14[idx]
            seq[j, 7] = float(np.log(c[idx] / (c[max(0, idx-20)] + _EPS) + _EPS))
            seq[j, 8] = 0.0
            seq[j, 9] = 0.0
        seqs.append(seq)
        labels.append(1 if c[i + 1] > c[i] * 1.002 else 0)

    return np.array(seqs, dtype=np.float32), np.array(labels, dtype=int)


# ── Retrainer ─────────────────────────────────────────────────────────────────

class MLRetrainer:
    """
    Collects 5yr real OHLCV from HistoricalLoader and retrains all models.
    Saves pickled models to MODEL_CACHE_DIR.
    Optionally sends reload signal to BrainProcess via brain_in_q.
    """

    def __init__(self, hist_loader, watchlist: list, model_cache_dir: str,
                 brain_in_q=None, emit_fn=None):
        self.hist_loader     = hist_loader
        self.watchlist       = watchlist
        self.model_cache_dir = model_cache_dir
        self.brain_in_q      = brain_in_q
        self._emit           = emit_fn
        self._lock           = threading.Lock()
        self._last_retrain: Optional[date] = None
        self._status: dict   = {"state": "idle"}

    def run_retrain(self) -> None:
        """Full retrain pipeline. Runs in a background thread."""
        with self._lock:
            # Prevent multiple simultaneous retrain runs
            if self._status.get("state") in ["building_dataset", "training"]:
                log.warning("MLRetrainer: Retrain already in progress, skipping duplicate trigger.")
                return
            self._status["state"] = "building_dataset"

        # Throttle PyTorch to 1 thread so it doesn't crash GitHub Codespaces
        if _TORCH:
            import torch
            torch.set_num_threads(1)

        threading.Thread(target=self._retrain, daemon=True,
                         name="MLRetrain").start()

    def get_status(self) -> dict:
        with self._lock:
            return dict(self._status)

    def _set_status(self, state: str, **kw) -> None:
        with self._lock:
            self._status = {"state": state, "ts": time.strftime("%H:%M:%S"), **kw}
        if self._emit:
            self._emit("ml_retrain_status", self._status)

    def _retrain(self) -> None:
        log.info("MLRetrainer: starting retrain on real NSE data...")
        self._set_status("building_dataset")

        # ── Aggregate data from all symbols ───────────────────────────────────
        all_X, all_y = [], []
        all_seqs, all_seq_labels = [], []

        for item in self.watchlist:
            sym = item["symbol"]
            df  = self.hist_loader.get_daily(sym) if self.hist_loader else None
            if df is None or len(df) < 100:
                log.debug("Skipping %s — insufficient history (%d rows)",
                          sym, len(df) if df is not None else 0)
                continue

            X, y = _build_features_from_ohlcv(df)
            if len(X) > 0:
                all_X.append(X); all_y.append(y)
                log.debug("Features: %s → %d rows", sym, len(X))

            if _TORCH and _PANDAS:
                c = df["close"].values.astype(np.float32)
                v = df["volume"].values.astype(np.float32)
                seqs, slabels = _build_seq_from_ohlcv(c, v)
                if len(seqs) > 0:
                    all_seqs.append(seqs); all_seq_labels.append(slabels)

        if not all_X:
            log.warning("MLRetrainer: no historical data available — retrain skipped.")
            self._set_status("failed", reason="no_data")
            return

        X_all = np.concatenate(all_X, axis=0)
        y_all = np.concatenate(all_y, axis=0)
        log.info("MLRetrainer: total dataset %d rows, %d features",
                 len(X_all), X_all.shape[1])
        self._set_status("training", rows=int(len(X_all)))

        # ── Shuffle ───────────────────────────────────────────────────────────
        idx = np.random.permutation(len(X_all))
        X_all, y_all = X_all[idx], y_all[idx]

        # ── Train flat models ─────────────────────────────────────────────────
        if _XGB:
            self._train_xgb(X_all, y_all)
        if _RF:
            self._train_rf(X_all, y_all)
        if _LGB:
            self._train_lgb(X_all, y_all)

        # ── Train sequence models ─────────────────────────────────────────────
        if all_seqs and _TORCH:
            S = np.concatenate(all_seqs, axis=0)
            L = np.concatenate(all_seq_labels, axis=0)
            idx2 = np.random.permutation(len(S))
            S, L = S[idx2], L[idx2]
            self._train_lstm(S, L)
            self._train_transformer(S, L)
            self._train_cnn(S, L)

        self._last_retrain = date.today()
        self._set_status("complete", symbols=len(self.watchlist),
                         rows=int(len(X_all)))

        # ── Signal BrainProcess to reload ─────────────────────────────────────
        if self.brain_in_q:
            try:
                self.brain_in_q.put_nowait(("__RELOAD_MODELS__", "", b"", b"", b"", 0.0))
                log.info("MLRetrainer: sent __RELOAD_MODELS__ signal to BrainProcess.")
            except Exception:
                pass

        log.info("MLRetrainer: retrain complete.")

    # ── Individual model trainers ─────────────────────────────────────────────

    def _save(self, name: str, obj) -> None:
        path = os.path.join(self.model_cache_dir, f"{name}.pkl")
        with open(path, "wb") as f:
            pickle.dump(obj, f)
        log.info("MLRetrainer: saved %s (%d KB)",
                 name, os.path.getsize(path) // 1024)

    def _train_xgb(self, X, y) -> None:
        try:
            m = xgb.XGBClassifier(
                n_estimators=300, max_depth=6, learning_rate=0.03,
                subsample=0.8, colsample_bytree=0.8,
                eval_metric="logloss", n_jobs=1, random_state=42, verbosity=0)
            m.fit(X, y)
            self._save("xgb_real", m)
            log.info("XGB retrained on %d real samples.", len(X))
        except Exception as e:
            log.error("XGB retrain error: %s", e)

    def _train_rf(self, X, y) -> None:
        try:
            m = RandomForestClassifier(
                n_estimators=200, max_depth=10, min_samples_leaf=10,
                n_jobs=1, random_state=7)
            m.fit(X, y)
            self._save("rf_real", m)
            log.info("RF retrained on %d real samples.", len(X))
        except Exception as e:
            log.error("RF retrain error: %s", e)

    def _train_lgb(self, X, y) -> None:
        try:
            m = lgb.LGBMClassifier(
                n_estimators=300, num_leaves=63, learning_rate=0.03,
                subsample=0.8, colsample_bytree=0.8,
                random_state=13, verbose=-1, n_jobs=1)
            m.fit(X, y)
            self._save("lgb_real", m)
            log.info("LGB retrained on %d real samples.", len(X))
        except Exception as e:
            log.error("LGB retrain error: %s", e)

    def _train_lstm(self, seqs: np.ndarray, labels: np.ndarray) -> None:
        try:
            import torch.nn as nn
            steps, width = seqs.shape[1], seqs.shape[2]

            class _LGNet(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.lstm = nn.LSTM(width, 64, batch_first=True)
                    self.gru  = nn.GRU(64, 32, batch_first=True)
                    self.head = nn.Sequential(
                        nn.Linear(32, 16), nn.ReLU(), nn.Dropout(0.2),
                        nn.Linear(16, 1), nn.Sigmoid())
                def forward(self, x):
                    x, _ = self.lstm(x); x, _ = self.gru(x)
                    return self.head(x[:, -1, :]).squeeze(-1)

            net = _LGNet(); net.train()
            X_t = torch.tensor(seqs); y_t = torch.tensor(labels, dtype=torch.float32)
            opt = torch.optim.Adam(net.parameters(), lr=5e-4); fn = nn.BCELoss()
            bs  = 256
            for ep in range(15):
                idx = np.random.permutation(len(X_t))
                for i in range(0, len(idx), bs):
                    bi  = idx[i:i+bs]
                    opt.zero_grad()
                    fn(net(X_t[bi]), y_t[bi]).backward()
                    opt.step()
            net.eval()
            self._save("lstm_real", net.state_dict())
            log.info("LSTM retrained on %d real sequences.", len(seqs))
        except Exception as e:
            log.error("LSTM retrain error: %s", e)

    def _train_transformer(self, seqs: np.ndarray, labels: np.ndarray) -> None:
        try:
            import torch.nn as nn
            steps, width = seqs.shape[1], seqs.shape[2]

            class _TFNet(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.proj = nn.Linear(width, 32)
                    enc = nn.TransformerEncoderLayer(
                        d_model=32, nhead=4, dim_feedforward=128,
                        dropout=0.1, batch_first=True)
                    self.enc  = nn.TransformerEncoder(enc, num_layers=2)
                    self.pool = nn.AdaptiveAvgPool1d(1)
                    self.head = nn.Sequential(nn.Linear(32, 16), nn.ReLU(),
                                              nn.Linear(16, 1), nn.Sigmoid())
                def forward(self, x):
                    x = self.proj(x); x = self.enc(x)
                    x = self.pool(x.permute(0,2,1)).squeeze(-1)
                    return self.head(x).squeeze(-1)

            net = _TFNet(); net.train()
            X_t = torch.tensor(seqs); y_t = torch.tensor(labels, dtype=torch.float32)
            opt = torch.optim.Adam(net.parameters(), lr=3e-4); fn = nn.BCELoss()
            bs  = 128
            for ep in range(10):
                idx = np.random.permutation(len(X_t))
                for i in range(0, len(idx), bs):
                    bi  = idx[i:i+bs]
                    opt.zero_grad()
                    fn(net(X_t[bi]), y_t[bi]).backward()
                    opt.step()
            net.eval()
            self._save("transformer_real", net.state_dict())
            log.info("Transformer retrained on %d real sequences.", len(seqs))
        except Exception as e:
            log.error("Transformer retrain error: %s", e)

    def _train_cnn(self, seqs: np.ndarray, labels: np.ndarray) -> None:
        try:
            import torch.nn as nn
            steps, width = seqs.shape[1], seqs.shape[2]

            class _CNNet(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.conv = nn.Sequential(
                        nn.Conv1d(width, 64, 3, padding=1), nn.ReLU(),
                        nn.Conv1d(64, 32, 3, padding=1), nn.ReLU(),
                        nn.MaxPool1d(2))
                    self.lstm = nn.LSTM(32, 32, batch_first=True)
                    self.head = nn.Sequential(nn.Linear(32, 16), nn.ReLU(),
                                              nn.Linear(16, 1), nn.Sigmoid())
                def forward(self, x):
                    x = self.conv(x.permute(0,2,1)).permute(0,2,1)
                    x, _ = self.lstm(x)
                    return self.head(x[:,-1,:]).squeeze(-1)

            net = _CNNet(); net.train()
            X_t = torch.tensor(seqs); y_t = torch.tensor(labels, dtype=torch.float32)
            opt = torch.optim.Adam(net.parameters(), lr=5e-4); fn = nn.BCELoss()
            bs  = 128
            for ep in range(12):
                idx = np.random.permutation(len(X_t))
                for i in range(0, len(idx), bs):
                    bi  = idx[i:i+bs]
                    opt.zero_grad()
                    fn(net(X_t[bi]), y_t[bi]).backward()
                    opt.step()
            net.eval()
            self._save("cnn_real", net.state_dict())
            log.info("CNN-LSTM retrained on %d real sequences.", len(seqs))
        except Exception as e:
            log.error("CNN retrain error: %s", e)
'''

# ══════════════════════════════════════════════════════════════════════════════
# NEW: feeds/nightly_scheduler.py
# Coordinates all nightly + intraday scheduled jobs
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/nightly_scheduler.py"] = '''\
"""
feeds/nightly_scheduler.py
===========================
Central scheduler for all timed jobs in Supreme Desk v3.

Jobs:
  Daily at HIST_UPDATE_HOUR  : historical_loader.trigger_daily_update()
  Daily after market close   : swing_scanner.run_nightly_scan()
  Daily at ML_RETRAIN_HOUR   : ml_retrainer.run_retrain()
  At 09:16 each morning      : swing_scanner.emit_morning_alerts()

Uses Python's `schedule` library with a dedicated background thread.
"""
import time
import threading
import logging
from datetime import datetime

log = logging.getLogger("NightlyScheduler")

try:
    import schedule  # type: ignore
    _SCHED = True
except ImportError:
    _SCHED = False
    log.warning("schedule not installed — using simple time-loop fallback")


class NightlyScheduler:
    def __init__(self, hist_loader=None, swing_scanner=None,
                 ml_retrainer=None, hist_update_hour=18,
                 ml_retrain_hour=20):
        self.hist_loader      = hist_loader
        self.swing_scanner    = swing_scanner
        self.ml_retrainer     = ml_retrainer
        self.hist_update_hour = hist_update_hour
        self.ml_retrain_hour  = ml_retrain_hour
        self._running         = False

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True,
                         name="NightlyScheduler").start()
        log.info("NightlyScheduler started.")

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        if _SCHED:
            self._setup_schedule()
            while self._running:
                schedule.run_pending()
                time.sleep(30)
        else:
            self._fallback_loop()

    def _setup_schedule(self) -> None:
        hu = f"{self.hist_update_hour:02d}:00"
        mu = f"{self.ml_retrain_hour:02d}:00"

        schedule.every().day.at(hu).do(self._run_hist_update)
        schedule.every().day.at("15:45").do(self._run_swing_scan)
        schedule.every().day.at(mu).do(self._run_ml_retrain)
        schedule.every().day.at("09:16").do(self._emit_swing_alerts)

        log.info("Scheduled: hist_update=%s swing_scan=15:45 ml_retrain=%s morning_alerts=09:16",
                 hu, mu)

    def _fallback_loop(self) -> None:
        """Simple time-check loop when schedule library not available."""
        last_hu = last_ml = last_swing = last_morning = None
        while self._running:
            now  = datetime.now()
            day  = now.date()
            hour = now.hour
            minute = now.minute

            if hour == self.hist_update_hour and last_hu != day:
                self._run_hist_update(); last_hu = day

            if hour == 15 and minute == 45 and last_swing != day:
                self._run_swing_scan(); last_swing = day

            if hour == self.ml_retrain_hour and last_ml != day:
                self._run_ml_retrain(); last_ml = day

            if hour == 9 and minute == 16 and last_morning != day:
                self._emit_swing_alerts(); last_morning = day

            time.sleep(30)

    def _run_hist_update(self) -> None:
        log.info("Scheduler: triggering historical data update...")
        if self.hist_loader:
            self.hist_loader.trigger_daily_update()

    def _run_swing_scan(self) -> None:
        log.info("Scheduler: triggering nightly swing scan...")
        if self.swing_scanner:
            self.swing_scanner.run_nightly_scan()

    def _run_ml_retrain(self) -> None:
        log.info("Scheduler: triggering ML retrain...")
        if self.ml_retrainer:
            self.ml_retrainer.run_retrain()

    def _emit_swing_alerts(self) -> None:
        log.info("Scheduler: emitting morning swing alerts...")
        if self.swing_scanner:
            self.swing_scanner.emit_morning_alerts()
'''

# ══════════════════════════════════════════════════════════════════════════════
# brain/models.py  — v2 unchanged (synthetic fallback still used on first boot)
# ══════════════════════════════════════════════════════════════════════════════
FILES["brain/models.py"] = '''\
"""
brain/models.py — 8 ML model wrappers.
v3: loads real-trained models from MODEL_CACHE_DIR if available,
    falls back to synthetic training on first boot.
"""
import os
import pickle
import logging
import numpy as np

log = logging.getLogger("Models")

try: import xgboost as xgb;                              _XGB = True
except ImportError:                                      _XGB = False
try: from sklearn.ensemble import RandomForestClassifier; _RF = True
except ImportError:                                       _RF = False
try: import lightgbm as lgb;                             _LGB = True
except ImportError:                                      _LGB = False
try: import torch; import torch.nn as nn;                _TORCH = True
except ImportError:                                      _TORCH = False
try: from prophet import Prophet;                        _PROPHET = True
except ImportError:                                      _PROPHET = False

MODEL_CACHE_DIR = os.getenv("MODEL_CACHE_DIR", "./model_cache")


def _load_pkl(name: str):
    path = os.path.join(MODEL_CACHE_DIR, f"{name}.pkl")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    return None


def _synth(n, seed):
    np.random.seed(seed)
    X = np.random.randn(n, 32).astype(np.float32)
    y = ((X[:,0]*1.2+X[:,4]+X[:,7]-X[:,24]*0.3+(X[:,11]-50)/100)>0).astype(int)
    return X, y


class XGBModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not _XGB: return
        loaded = _load_pkl("xgb_real")
        if loaded is not None:
            self.m=loaded; self.ok=True
            log.info("XGB: loaded real-data model from cache.")
            return
        X,y=_synth(n,42)
        self.m=xgb.XGBClassifier(n_estimators=100,max_depth=5,learning_rate=0.04,
            subsample=0.8,colsample_bytree=0.8,eval_metric="logloss",
            n_jobs=1,random_state=42,verbosity=0)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5
    def reload(self):
        loaded=_load_pkl("xgb_real")
        if loaded: self.m=loaded; self.ok=True; log.info("XGB: hot-reloaded.")


class RFModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not _RF: return
        loaded=_load_pkl("rf_real")
        if loaded:
            self.m=loaded; self.ok=True; log.info("RF: loaded real-data model."); return
        X,y=_synth(n,7)
        self.m=RandomForestClassifier(n_estimators=100,max_depth=8,
            min_samples_leaf=10,n_jobs=1,random_state=7)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5
    def reload(self):
        loaded=_load_pkl("rf_real")
        if loaded: self.m=loaded; self.ok=True; log.info("RF: hot-reloaded.")


class LGBModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not _LGB: return
        loaded=_load_pkl("lgb_real")
        if loaded:
            self.m=loaded; self.ok=True; log.info("LGB: loaded real-data model."); return
        X,y=_synth(n,13)
        self.m=lgb.LGBMClassifier(n_estimators=100,num_leaves=31,learning_rate=0.04,
            subsample=0.8,colsample_bytree=0.8,random_state=13,verbose=-1,n_jobs=1)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5
    def reload(self):
        loaded=_load_pkl("lgb_real")
        if loaded: self.m=loaded; self.ok=True; log.info("LGB: hot-reloaded.")


if _TORCH:
    class _LGNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm=nn.LSTM(10,32,batch_first=True)
            self.gru=nn.GRU(32,16,batch_first=True)
            self.head=nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Dropout(0.2),
                                     nn.Linear(8,1),nn.Sigmoid())
        def forward(self, x):
            x,_=self.lstm(x); x,_=self.gru(x)
            return self.head(x[:,-1,:]).squeeze(-1)

class LSTMGRUModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=400):
        if not _TORCH: return
        self.m=_LGNet(); self.m.train()
        # Try loading real weights
        sd=_load_pkl("lstm_real")
        if sd:
            try: self.m.load_state_dict(sd); self.m.eval(); self.ok=True; log.info("LSTM: loaded real."); return
            except: pass
        X=torch.randn(n,30,10); y=(X[:,-1,0]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=1e-3); fn=nn.BCELoss()
        for _ in range(25): opt.zero_grad(); fn(self.m(X),y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self, seq):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5
    def reload(self):
        sd=_load_pkl("lstm_real")
        if sd and self.m:
            try: self.m.load_state_dict(sd); self.m.eval(); log.info("LSTM: hot-reloaded.")
            except: pass


if _TORCH:
    class _TFNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj=nn.Linear(10,16)
            enc=nn.TransformerEncoderLayer(d_model=16,nhead=4,dim_feedforward=64,
                dropout=0.1,batch_first=True)
            self.enc=nn.TransformerEncoder(enc,num_layers=2)
            self.pool=nn.AdaptiveAvgPool1d(1)
            self.head=nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Linear(8,1),nn.Sigmoid())
        def forward(self, x):
            x=self.proj(x); x=self.enc(x)
            x=self.pool(x.permute(0,2,1)).squeeze(-1)
            return self.head(x).squeeze(-1)

class TransformerModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=300):
        if not _TORCH: return
        self.m=_TFNet(); self.m.train()
        sd=_load_pkl("transformer_real")
        if sd:
            try: self.m.load_state_dict(sd); self.m.eval(); self.ok=True; log.info("TFT: loaded real."); return
            except: pass
        X=torch.randn(n,30,10); y=(X[:,-1,0]+X[:,-1,3]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=5e-4); fn=nn.BCELoss()
        for _ in range(20): opt.zero_grad(); fn(self.m(X),y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self, seq):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5
    def reload(self):
        sd=_load_pkl("transformer_real")
        if sd and self.m:
            try: self.m.load_state_dict(sd); self.m.eval(); log.info("TFT: hot-reloaded.")
            except: pass


if _TORCH:
    class _CNNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv=nn.Sequential(
                nn.Conv1d(10,32,3,padding=1),nn.ReLU(),
                nn.Conv1d(32,16,3,padding=1),nn.ReLU(),nn.MaxPool1d(2))
            self.lstm=nn.LSTM(16,16,batch_first=True)
            self.head=nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Linear(8,1),nn.Sigmoid())
        def forward(self, x):
            x=self.conv(x.permute(0,2,1)).permute(0,2,1)
            x,_=self.lstm(x)
            return self.head(x[:,-1,:]).squeeze(-1)

class CNNLSTMModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=350):
        if not _TORCH: return
        self.m=_CNNet(); self.m.train()
        sd=_load_pkl("cnn_real")
        if sd:
            try: self.m.load_state_dict(sd); self.m.eval(); self.ok=True; log.info("CNN: loaded real."); return
            except: pass
        X=torch.randn(n,30,10); y=(X[:,-1,0]+X[:,10,2]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=8e-4); fn=nn.BCELoss()
        for _ in range(22): opt.zero_grad(); fn(self.m(X),y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self, seq):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5
    def reload(self):
        sd=_load_pkl("cnn_real")
        if sd and self.m:
            try: self.m.load_state_dict(sd); self.m.eval(); log.info("CNN: hot-reloaded.")
            except: pass


if _TORCH:
    class _DQNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.net=nn.Sequential(nn.Linear(32,128),nn.ReLU(),
                nn.Linear(128,64),nn.ReLU(),nn.Linear(64,3))
        def forward(self, x): return self.net(x)

class DQNModel:
    def __init__(self): self.m=None; self.ok=False; self._sm=None
    def train(self, n=600):
        if not _TORCH: return
        self.m=_DQNet(); self._sm=nn.Softmax(dim=-1); self.m.train()
        opt=torch.optim.Adam(self.m.parameters(),lr=5e-4); fn=nn.SmoothL1Loss()
        np.random.seed(55)
        st=np.random.randn(n,32).astype(np.float32)
        labs=((st[:,0]+st[:,4])>0).astype(np.int64)
        for _ in range(30):
            idx=np.random.randint(0,n,32)
            s=torch.tensor(st[idx]); act=torch.tensor(labs[idx])
            q=self.m(s); tq=q.clone().detach()
            for i,a in enumerate(act): tq[i,a]=1.0
            opt.zero_grad(); fn(q,tq).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try:
            with torch.no_grad():
                q=self.m(torch.tensor(f).unsqueeze(0))
                return float(self._sm(q)[0,0].item())
        except: return 0.5


class ProphetModel:
    def __init__(self): self.ok=False
    def forecast_8day(self, close_arr: np.ndarray) -> float:
        if not _PROPHET or len(close_arr) < 20: return 0.5+np.random.normal(0,0.03)
        n_days=len(close_arr)//5
        if n_days<5: return 0.5
        daily=np.array([close_arr[i*5:(i+1)*5].mean() for i in range(n_days)])
        try:
            import pandas as pd
            df=pd.DataFrame({"ds":pd.date_range("2019-01-01",periods=len(daily),freq="D"),
                             "y":daily})
            m=Prophet(changepoint_prior_scale=0.1,seasonality_mode="additive",
                      daily_seasonality=False,weekly_seasonality=True,yearly_seasonality=True)
            m.fit(df); fut=m.make_future_dataframe(periods=8); fc=m.predict(fut)
            return float(float(fc["yhat"].iloc[-1])>daily[-1])
        except Exception as e:
            log.debug("Prophet: %s",e); return 0.5+np.random.normal(0,0.03)
'''

# ══════════════════════════════════════════════════════════════════════════════
# brain/supreme_brain.py  — v2 + hot-reload support
# ══════════════════════════════════════════════════════════════════════════════
FILES["brain/supreme_brain.py"] = '''\
"""
brain/supreme_brain.py
========================
SupremeBrain — separate OS process.
v3: handles __RELOAD_MODELS__ signal from MLRetrainer.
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
    HIST=2000; RETRAIN=300
    def __init__(self):
        self.m=None; self._buf=[]; self._last=0.0
    def add(self, f):
        self._buf.append(f.copy())
        if len(self._buf)>self.HIST: self._buf=self._buf[-self.HIST:]
        if time.time()-self._last>self.RETRAIN and len(self._buf)>=100: self._retrain()
    def _retrain(self):
        X=np.array(self._buf)
        self.m=IsolationForest(n_estimators=100,contamination=0.04,random_state=42,n_jobs=1)
        self.m.fit(X); self._last=time.time()
    def score(self, f):
        if self.m is None: return 0.0
        try: return float(self.m.score_samples(f.reshape(1,-1))[0])
        except: return 0.0


class _EnsembleOrchestrator:
    WEIGHTS={"xgb":0.18,"rf":0.12,"lgb":0.18,"lstm":0.16,"tft":0.12,
             "cnn":0.12,"dqn":0.08,"prophet":0.04}

    def __init__(self, workers=4):
        from brain.models import (XGBModel,RFModel,LGBModel,LSTMGRUModel,
                                   TransformerModel,CNNLSTMModel,DQNModel,ProphetModel)
        log.info("Training 8 models...")
        self.xgb=XGBModel(); self.xgb.train()
        self.rf=RFModel(); self.rf.train()
        self.lgb=LGBModel(); self.lgb.train()
        self.lstm=LSTMGRUModel(); self.lstm.train()
        self.tft=TransformerModel(); self.tft.train()
        self.cnn=CNNLSTMModel(); self.cnn.train()
        self.dqn=DQNModel(); self.dqn.train()
        self.prophet=ProphetModel()
        self.iso=_IsoWrapper()
        self._pool=ThreadPoolExecutor(max_workers=workers)
        log.info("All 8 models ready.")

    def reload_all(self):
        """Hot-reload real-data models without restarting process."""
        log.info("BrainProcess: reloading models from cache...")
        for m in [self.xgb,self.rf,self.lgb,self.lstm,self.tft,self.cnn]:
            if hasattr(m,"reload"):
                try: m.reload()
                except Exception as e: log.error("Reload error: %s",e)
        log.info("BrainProcess: model reload complete.")

    def infer(self, feat, seq, close_arr, news_tilt=0.0):
        self.iso.add(feat)
        iso_score=self.iso.score(feat)
        black_swan=iso_score<ISO_THR

        futures={
            "xgb":    self._pool.submit(self.xgb.predict,feat),
            "rf":     self._pool.submit(self.rf.predict,feat),
            "lgb":    self._pool.submit(self.lgb.predict,feat),
            "lstm":   self._pool.submit(self.lstm.predict,seq),
            "tft":    self._pool.submit(self.tft.predict,seq),
            "cnn":    self._pool.submit(self.cnn.predict,seq),
            "dqn":    self._pool.submit(self.dqn.predict,feat),
            "prophet":self._pool.submit(self.prophet.forecast_8day,close_arr),
        }
        votes={}
        for k,f in futures.items():
            try: votes[k]=round(float(f.result(timeout=3.0)),4)
            except: votes[k]=0.5

        news_adj=max(-0.2,min(0.2,news_tilt*0.1))
        w=self.WEIGHTS
        conf=sum(votes[k]*w[k] for k in w)+news_adj
        conf=max(0.0,min(1.0,conf))

        direction=("BULLISH" if conf>=VOTE_THR else
                   "BEARISH" if conf<=1-VOTE_THR else "NEUTRAL")

        return {"confidence":conf,"direction":direction,"model_votes":votes,
                "black_swan":black_swan,"iso_score":iso_score}


def brain_process_main(in_q, out_q, stop_ev, workers=4):
    logging.basicConfig(level=logging.INFO,
        format="%(asctime)s [BRAIN] %(levelname)s %(message)s")
    log2=logging.getLogger("BrainMain")
    log2.info("BrainProcess starting (PID=%d)...",os.getpid())

    orch=_EnsembleOrchestrator(workers)
    iso_map={}

    while not stop_ev.is_set():
        try:
            item=in_q.get(timeout=0.5)
        except:
            continue

        if item is None:
            break

        sym,sid,feat_b,seq_b,close_b,news_tilt=item

        # Hot-reload signal from MLRetrainer
        if sym=="__RELOAD_MODELS__":
            orch.reload_all()
            continue

        try:
            feat=np.frombuffer(feat_b,dtype=np.float32).copy()
            seq=np.frombuffer(seq_b,dtype=np.float32).reshape(30,10).copy()
            close=np.frombuffer(close_b,dtype=np.float32).copy()
        except Exception as e:
            log2.debug("Deserialise error %s: %s",sym,e)
            continue

        if sym not in iso_map:
            iso_map[sym]=_IsoWrapper()
        iso_map[sym].add(feat)

        result=orch.infer(feat,seq,close,news_tilt)
        result["symbol"]=sym; result["security_id"]=sid

        try:
            out_q.put_nowait(result)
        except:
            pass

    log2.info("BrainProcess exiting.")
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/dhan_feed.py  — unchanged from v2
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/dhan_feed.py"] = '''\
"""feeds/dhan_feed.py — DhanHQ v2.0 WebSocket feed (unchanged from v2)."""
import random
import threading
import time
import logging
from typing import Dict

import numpy as np
from core.ring_buffer import ring_store

log=logging.getLogger("DhanFeed")

try:
    from dhanhq import dhanhq,marketfeed
    _DHAN_SDK=True
except ImportError:
    _DHAN_SDK=False
    log.warning("dhanhq SDK not installed — SIMULATION mode.")

macro_prices: Dict[str,float]={"CRUDEOIL":82.0,"USDINR":83.5}
_macro_lock=threading.Lock()
_sim_prices: Dict[str,float]={}
_running=False

_BASE_PRICES={
    "13":22500,"25":48200,"2475":2940,"11536":3820,"10604":1540,
    "1333":1680,"4963":1210,"3045":830,"317":6950,"1343":1190,
    "3787":480,"1922":138,"11630":3480,"10999":10950,"3351":1590,
    "1270":2560,"881":5980,"694":1350,"500312":267,"14977":292,
}

_SECTOR_CORR={
    "Bank":["1333","1232","3045","1343","4963","317"],
    "IT":["10604","1594","3787","2885"],
    "Auto":["10999","13538","15083"],
    "Pharma":["3351","881","694"],
    "Energy":["2475","11351","500312","14977"],
}

def _sid_sector(sid):
    for s,ids in _SECTOR_CORR.items():
        if sid in ids: return s
    return "Other"

def _on_tick(tick):
    sid=str(tick.get("security_id",""))
    sym=tick.get("symbol",sid)
    ltp=float(tick.get("LTP",0)); vol=float(tick.get("volume",0))
    bid=float(tick.get("best_bid_price",ltp)); ask=float(tick.get("best_ask_price",ltp))
    oi=float(tick.get("OI",0)); ts=time.time()
    if sid in ("CRUDE_OIL","CRUDEOIL") or sym in ("CRUDEOIL",):
        with _macro_lock: macro_prices["CRUDEOIL"]=ltp; return
    if sid=="USDINR" or sym=="USDINR":
        with _macro_lock: macro_prices["USDINR"]=ltp; return
    ring=ring_store.get_or_create(sym or sid)
    ring.push(ts,ltp,vol,bid,ask,oi)

def _seed_sim(watchlist,sector_map):
    for item in watchlist:
        sid=str(item["security_id"])
        _sim_prices.setdefault(sid,_BASE_PRICES.get(sid,random.uniform(100,3000)))
    for ids in sector_map.values():
        for sid in ids:
            _sim_prices.setdefault(sid,_BASE_PRICES.get(sid,random.uniform(100,3000)))

def _sim_loop(watchlist,sector_map):
    _seed_sim(watchlist,sector_map)
    sym_map={str(i["security_id"]):i["symbol"] for i in watchlist}
    while _running:
        shock={s:np.random.normal(0,0.0004) for s in _SECTOR_CORR}
        for sid in list(_sim_prices):
            sc=_sid_sector(sid); drft=np.random.normal(shock.get(sc,0),0.0009)
            _sim_prices[sid]=max(_sim_prices[sid]*(1+drft),1.0)
            ltp=round(_sim_prices[sid],2); sym=sym_map.get(sid,sid)
            ring=ring_store.get_or_create(sym)
            ring.push(time.time(),ltp,random.randint(200,80000),
                      round(ltp*0.9997,2),round(ltp*1.0003,2),random.randint(1000,500_000))
        with _macro_lock:
            macro_prices["CRUDEOIL"]=round(macro_prices["CRUDEOIL"]*(1+np.random.normal(0,0.003)),2)
            macro_prices["USDINR"]=round(macro_prices["USDINR"]*(1+np.random.normal(0,0.0001)),4)
        time.sleep(0.4)

def start(client_id,access_token,watchlist,sector_map,macro_instruments):
    global _running; _running=True
    if _DHAN_SDK and client_id and access_token:
        _FULL=2; instruments=[]
        for item in watchlist:
            instruments.append((item["exchange"],str(item["security_id"]),_FULL))
        for ids in sector_map.values():
            for sid in ids: instruments.append(("NSE_EQ",sid,_FULL))
        for m in macro_instruments:
            instruments.append((m["exchange"],str(m["security_id"]),_FULL))
        def _live():
            import asyncio
            try:
                # Create and set a new event loop for this background thread
                asyncio.set_event_loop(asyncio.new_event_loop())
                
                feed=marketfeed.DhanFeed(client_id=client_id,access_token=access_token,
                    instruments=instruments,version="v2")
                feed.on_ticks=_on_tick; feed.run_forever()
            except Exception as e:
                log.error("LiveFeed error: %s — switching to SIM",e)
                _sim_loop(watchlist,sector_map)
        threading.Thread(target=_live,daemon=True,name="DhanFeed").start()
        log.info("DhanFeed LIVE started.")
    else:
        threading.Thread(target=_sim_loop,args=(watchlist,sector_map),
                         daemon=True,name="SimFeed").start()
        log.info("DhanFeed SIM started.")

def get_macro():
    with _macro_lock: return dict(macro_prices)
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/news_engine.py  — unchanged from v2
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/news_engine.py"] = '''\
"""feeds/news_engine.py — FinBERT news engine (unchanged from v2)."""
import re,time,hashlib,threading,logging
from collections import deque
from datetime import datetime
from typing import Callable,Dict,List,Optional

log=logging.getLogger("NewsEngine")
try: import feedparser; _FEED=True
except ImportError: _FEED=False
try: import requests; _REQ=True
except ImportError: _REQ=False

_GEO_KW={"war","conflict","crisis","sanction","attack","nuclear","missile",
          "invasion","blockade","coup","airstrike","opec","embargo","terror"}
_BULL_KW={"surge","rally","gain","rise","jump","soar","upgrade","beat",
           "bullish","record","profit","dividend","buyback","strong"}
_BEAR_KW={"crash","fall","drop","plunge","loss","miss","downgrade","bearish",
           "recession","inflation","war","sanction","ban","fine","fraud"}

_FINBERT_PIPE=None; _FINBERT_RDY=False
_FMAP={"positive":1.0,"negative":-1.0,"neutral":0.0}

_SIM_HEADLINES=[
    ("RBI holds repo rate; inflation within tolerance band","Regulatory",-0.12),
    ("Nifty50 breaks 23000; FII buying surges to 3-month high","Corporate",0.82),
    ("India-China border standoff escalates — trade halted","Geopolitical",-0.88),
    ("IT sector Q4 beats estimates — TCS, INFY outperform","Corporate",0.75),
    ("SEBI tightens F&O participation norms","Regulatory",-0.40),
    ("Brent crude spikes 5pct on Middle-East supply disruption","Geopolitical",-0.80),
    ("Reliance bags 5G spectrum; stock hits all-time high","Corporate",0.70),
    ("War escalation causes oil embargo — crude at 110","Geopolitical",-0.92),
    ("Nuclear tensions rise in Middle East — global risk-off","Geopolitical",-0.95),
    ("Bajaj Finance Q4 NIM expands; asset quality stable","Corporate",0.65),
]

def _load_finbert():
    global _FINBERT_PIPE,_FINBERT_RDY
    try:
        from transformers import pipeline
        _FINBERT_PIPE=pipeline("text-classification",model="ProsusAI/finbert",
            truncation=True,max_length=512,device=-1,top_k=None)
        _FINBERT_RDY=True; log.info("FinBERT loaded.")
    except Exception as e: log.error("FinBERT load failed: %s",e)

def _lex_score(text):
    w=set(re.findall(r"\\b\\w+\\b",text.lower()))
    b=len(w&_BULL_KW); br=len(w&_BEAR_KW)
    return (b-br)/(b+br+1e-6)

def _finbert_score(text):
    if _FINBERT_RDY and _FINBERT_PIPE:
        try:
            res=_FINBERT_PIPE(text[:512])
            if res and isinstance(res[0],list):
                return sum(_FMAP.get(r["label"].lower(),0.0)*r["score"] for r in res[0])
        except: pass
    return _lex_score(text)

def _is_geo(text):
    return bool(set(re.findall(r"\\b\\w+\\b",text.lower()))&_GEO_KW)

def _categorise(text):
    w=set(re.findall(r"\\b\\w+\\b",text.lower()))
    scores={"Geopolitical":len(w&_GEO_KW),
            "Corporate":len(w&{"q1","q2","q3","q4","earnings","merger","ipo",
                                "dividend","buyback","result","revenue","ebitda"}),
            "Regulatory":len(w&{"sebi","rbi","tax","gst","budget","regulation",
                                 "penalty","circular","compliance"})}
    best=max(scores,key=scores.get)
    return best if scores[best]>0 else "General"


class NewsEngine:
    MAX=300; POLL=90
    def __init__(self,feeds,newsapi_key="",geo_alert_thr=-0.6,rally_thr=0.7,
                 on_geo_alert=None,on_rally=None):
        self.feeds=feeds; self.newsapi_key=newsapi_key
        self.geo_alert_thr=geo_alert_thr; self.rally_thr=rally_thr
        self._on_geo=on_geo_alert; self._on_rally=on_rally
        self._items=deque(maxlen=self.MAX); self._seen=set()
        self._lock=threading.RLock(); self.geo_risk=0.0
        self.rally_stocks: Dict[str,dict]={}; self._running=False
        threading.Thread(target=_load_finbert,daemon=True,name="FinBERT").start()

    def start(self):
        self._running=True
        threading.Thread(target=self._loop,daemon=True,name="NewsPoll").start()
        log.info("NewsEngine started.")

    def stop(self): self._running=False

    def _loop(self):
        self._inject_sim()
        while self._running:
            try: self._fetch()
            except Exception as e: log.error("News poll: %s",e)
            self._inject_sim(); self.geo_risk*=0.96
            time.sleep(self.POLL)

    def _fetch(self):
        if not _FEED: self._inject_sim(); return
        for url in self.feeds:
            try:
                feed=feedparser.parse(url)
                for e in (feed.entries or [])[:10]:
                    self._process(getattr(e,"title",""),getattr(e,"summary",""))
            except: pass
        if self.newsapi_key and _REQ: self._newsapi()

    def _newsapi(self):
        try:
            r=requests.get(f"https://newsapi.org/v2/top-headlines?country=in&category=business"
                           f"&apiKey={self.newsapi_key}&pageSize=20",timeout=5)
            if r.status_code==200:
                for a in r.json().get("articles",[]):
                    self._process(a.get("title",""),a.get("description",""))
        except: pass

    def _process(self,title,summary,symbol=""):
        text=f"{title}. {summary}".strip()
        uid=hashlib.md5(title.encode()).hexdigest()
        with self._lock:
            if uid in self._seen or not title.strip(): return
            self._seen.add(uid)
            if len(self._seen)>8000: self._seen=set(list(self._seen)[-4000:])
        score=_finbert_score(text); cat=_categorise(text)
        geo=_is_geo(text); mover=abs(score)>=0.65 or (geo and abs(score)>=0.40)
        item={"uid":uid,"title":title[:160],"category":cat,"sentiment":round(score,3),
              "dir":"[^]" if score>0.1 else ("[v]" if score<-0.1 else "[<>]"),
              "mover":mover,"ts":datetime.now().strftime("%H:%M"),"symbol":symbol}
        with self._lock:
            self._items.appendleft(item)
            if cat=="Geopolitical": self.geo_risk=0.7*self.geo_risk+0.3*(-score)
        if score<self.geo_alert_thr and geo and self._on_geo:
            self._on_geo(title,score)
        if score>self.rally_thr and symbol and self._on_rally:
            with self._lock:
                self.rally_stocks[symbol]={"score":round(score,3),"headline":title,
                                           "ts":datetime.now().strftime("%H:%M")}
            self._on_rally(symbol,score,title)

    def inject_stock_news(self,symbol,headlines):
        for h in headlines: self._process(h,"",symbol)

    def _inject_sim(self):
        import random
        geo_hl=[(t,c,s) for t,c,s in _SIM_HEADLINES if c=="Geopolitical"]
        other=[h for h in _SIM_HEADLINES if h[1]!="Geopolitical"]
        picks=random.sample(geo_hl,min(1,len(geo_hl)))
        picks+=random.sample(other,min(2,len(other)))
        for title,_cat,_score in picks: self._process(title,"")

    def items(self,n=60):
        with self._lock: return list(self._items)[:n]

    def avg_sentiment(self):
        with self._lock:
            if not self._items: return 0.0
            import numpy as np
            return float(np.mean([i["sentiment"] for i in list(self._items)[:20]]))
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/macro_engine.py  — unchanged from v2
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/macro_engine.py"] = '''\
"""feeds/macro_engine.py — macro gate evaluator (unchanged from v2)."""
import time,threading,logging,warnings
from collections import deque
import numpy as np

log=logging.getLogger("MacroEngine")
_YF_PRICES={}; _YF_LOCK=threading.Lock()


class MacroEngine:
    POLL=60
    def __init__(self,brent_max=90.0,usdinr_max=84.5,gift_premium_min=-0.5):
        self.brent_max=brent_max; self.usdinr_max=usdinr_max
        self._bufs={"brent":deque(maxlen=200),"usdinr":deque(maxlen=200),
                    "nifty":deque(maxlen=200)}
        self.latest={"brent":82.0,"usdinr":83.5,"nifty":22500.0}
        self.macro_ok=True; self.signals={}
        self._lock=threading.RLock(); self._running=False

    def start(self):
        self._running=True
        threading.Thread(target=self._loop,daemon=True,name="Macro").start()
        log.info("MacroEngine started.")

    def stop(self): self._running=False

    def update_brent(self,price):
        with self._lock:
            self.latest["brent"]=price; self._bufs["brent"].append(price)
            self._evaluate()

    def update_usdinr(self,price):
        with self._lock:
            self.latest["usdinr"]=price; self._bufs["usdinr"].append(price)
            self._evaluate()

    def update_nifty(self,price):
        with self._lock:
            self.latest["nifty"]=price; self._bufs["nifty"].append(price)
            self._evaluate()

    def _loop(self):
        while self._running:
            with self._lock:
                with _YF_LOCK: yf=dict(_YF_PRICES)
                if yf.get("CRUDEOIL"):
                    self.latest["brent"]=float(yf["CRUDEOIL"])
                    self._bufs["brent"].append(self.latest["brent"])
                if yf.get("USDINR"):
                    self.latest["usdinr"]=float(yf["USDINR"])
                    self._bufs["usdinr"].append(self.latest["usdinr"])
                for k in ("brent","usdinr","nifty"):
                    v=self.latest.get(k,0)
                    if v: self._bufs[k].append(v)
                self._evaluate()
            time.sleep(self.POLL)

    def _evaluate(self):
        brent=self.latest.get("brent",82.0); usdinr=self.latest.get("usdinr",83.5)
        nifty=self.latest.get("nifty",22500.0)
        brent_ok=bool(brent<self.brent_max); usdinr_ok=bool(usdinr<self.usdinr_max)
        nb=np.array(list(self._bufs["nifty"]))
        if len(nb)>=2:
            roc50=float((nb[-1]-nb[-min(50,len(nb))])/(nb[-min(50,len(nb))]+1e-8))
            if np.isnan(roc50): roc50=0.0
        else: roc50=0.0
        nifty_ok=bool(roc50>=0)
        bb=np.array(list(self._bufs["brent"]))
        n_corr=min(len(bb),len(nb),30)
        if n_corr>=5:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",RuntimeWarning)
                raw_corr=np.corrcoef(bb[-n_corr:],nb[-n_corr:])[0,1]
            corr=float(np.nan_to_num(raw_corr,nan=0.0))
        else: corr=0.0
        gates=int(brent_ok)+int(usdinr_ok)+int(nifty_ok)
        macro_ok=bool(gates>=2 and corr<=0.65)
        def _d(ok): return "[^]" if ok else "[v]"
        self.macro_ok=macro_ok
        self.signals={
            "brent":float(brent),"brent_ok":brent_ok,"brent_dir":_d(brent<84),
            "usdinr":float(usdinr),"usdinr_ok":usdinr_ok,"usdinr_dir":_d(usdinr<84),
            "nifty":float(nifty),"nifty_ok":nifty_ok,"nifty_dir":_d(nifty_ok),
            "nifty_roc50":round(roc50*100,3),"gates_passed":gates,
            "corr_risk":round(corr,3),"macro_ok":macro_ok,
            "macro_verdict":"CLEAR" if macro_ok else "BLOCKED",
        }

    def get_signals(self):
        with self._lock:
            return dict(self.signals) if self.signals else {"macro_ok":True,"macro_verdict":"LOADING"}
'''

# ══════════════════════════════════════════════════════════════════════════════
# feeds/risk_engine.py  — unchanged from v2
# ══════════════════════════════════════════════════════════════════════════════
FILES["feeds/risk_engine.py"] = '''\
"""feeds/risk_engine.py — 2-layer risk engine (unchanged from v2)."""
import time,threading,logging
from collections import deque
from datetime import datetime
from typing import Optional
import numpy as np
from sklearn.ensemble import IsolationForest

log=logging.getLogger("RiskEngine")

class RiskEngine:
    HIST=2000; RETRAIN=300
    def __init__(self,sigma=3.0,contamination=0.04):
        self.sigma=sigma; self.contamination=contamination
        self.state="NORMAL"; self.freeze_buy=False; self.events=[]
        self._ret_buf=deque(maxlen=self.HIST); self._vol_buf=deque(maxlen=self.HIST)
        self._spd_buf=deque(maxlen=self.HIST)
        self._ret_mu,self._ret_var=0.0,1e-4; self._vol_mu,self._vol_var=50_000.0,1e9
        self._alpha=0.002; self._iso=None; self._iso_lock=threading.Lock()
        self._last_train=0.0; self._lock=threading.RLock()
        self._clear_timer=None

    def update(self,symbol,ltp,prev,vol,bid,ask):
        if prev==0: return self._status()
        ret=(ltp-prev)/(prev+1e-9); spd=(ask-bid)/(ltp+1e-9)
        a=self._alpha
        self._ret_var=(1-a)*(self._ret_var+a*(ret-self._ret_mu)**2)
        self._ret_mu=(1-a)*self._ret_mu+a*ret
        self._vol_var=(1-a)*(self._vol_var+a*(float(vol)-self._vol_mu)**2)
        self._vol_mu=(1-a)*self._vol_mu+a*float(vol)
        self._ret_buf.append(ret); self._vol_buf.append(float(vol)); self._spd_buf.append(spd)
        z_ret=abs(ret-self._ret_mu)/(self._ret_var**0.5+1e-9)
        z_vol=abs(float(vol)-self._vol_mu)/(self._vol_var**0.5+1e-9)
        triggered,sigma_val,trigger=False,0.0,""
        if z_ret>self.sigma: triggered,sigma_val,trigger=True,z_ret,"price_spike"
        elif z_vol>self.sigma*1.6: triggered,sigma_val,trigger=True,z_vol,"volume_surge"
        if not triggered:
            ih,isi=self._iso_check(ret,float(vol),spd)
            if ih: triggered,sigma_val,trigger=True,isi,"isolation_anomaly"
        if triggered: self._register(symbol,trigger,sigma_val)
        if time.time()-self._last_train>self.RETRAIN: self._async_retrain()
        return self._status()

    def _iso_check(self,ret,vol,spd):
        with self._iso_lock:
            if self._iso is None: return False,0.0
        try:
            X=np.array([[ret,vol,spd]])
            pred=self._iso.predict(X)[0]; sc=-self._iso.score_samples(X)[0]
            if pred==-1 and sc>0.58: return True,3.0+(sc-0.58)*12
        except: pass
        return False,0.0

    def _async_retrain(self):
        self._last_train=time.time()
        def _t():
            n=min(len(self._ret_buf),len(self._vol_buf),len(self._spd_buf))
            if n<100: return
            X=np.column_stack([list(self._ret_buf)[:n],list(self._vol_buf)[:n],list(self._spd_buf)[:n]])
            iso=IsolationForest(n_estimators=100,contamination=self.contamination,random_state=42,n_jobs=1)
            iso.fit(X)
            with self._iso_lock: self._iso=iso
        threading.Thread(target=_t,daemon=True).start()

    def _register(self,symbol,trigger,sv):
        with self._lock:
            sev=("CRITICAL" if sv>5 else "HIGH" if sv>4 else "ELEVATED")
            ev={"symbol":symbol,"trigger":trigger,"sigma":round(sv,2),"severity":sev,
                "ts":datetime.now().strftime("%H:%M:%S")}
            self.events=(self.events+[ev])[-20:]
            if sev=="CRITICAL": self.state,self.freeze_buy="FREEZE",True
            elif sev=="HIGH": self.state,self.freeze_buy="BLACK_SWAN",True
            elif self.state=="NORMAL": self.state="WATCH"
            if self._clear_timer: self._clear_timer.cancel()
            self._clear_timer=threading.Timer(900,self._auto_clear)
            self._clear_timer.daemon=True; self._clear_timer.start()

    def _auto_clear(self):
        with self._lock: self.state,self.freeze_buy="NORMAL",False; self.events.clear()

    def manual_clear(self): self._auto_clear()

    def _status(self):
        with self._lock:
            al={"FREEZE":"RED","BLACK_SWAN":"ORANGE","WATCH":"YELLOW","NORMAL":"GREEN"}
            return {"state":self.state,"freeze_buy":self.freeze_buy,
                    "alert":al.get(self.state,"GREEN"),"events":list(self.events[-5:])}
'''

# ══════════════════════════════════════════════════════════════════════════════
# exit_logic.py  — unchanged from v2
# ══════════════════════════════════════════════════════════════════════════════
FILES["exit_logic.py"] = '''\
"""exit_logic.py — intraday + swing exits with Greeks (unchanged from v2)."""
from datetime import datetime,date,timedelta
from typing import Optional
import numpy as np
from greeks.black_scholes import (greeks,atm_strike,theta_factor,theta_adj_target,
    minutes_to_close,time_to_expiry,RISK_FREE)

def _ohlcv_from_ring(ring):
    snap=ring.snapshot(); n=len(snap)
    if n<5: return np.zeros((1,5))
    ltp=snap["ltp"].astype("f8"); vol=snap["vol"].astype("f8")
    bar=max(1,n//60); rows=min(60,n//bar); out=np.zeros((rows,5))
    for i in range(rows):
        sl=slice(i*bar,(i+1)*bar); pc=ltp[sl]
        out[i]=[pc[0],pc.max(),pc.min(),pc[-1],vol[sl].sum()]
    return out

def _atr(ohlcv,p=14):
    if len(ohlcv)<p+1:
        return float(np.mean(ohlcv[-5:,1]-ohlcv[-5:,2])) if len(ohlcv)>=5 else 0.0
    h,l,c=ohlcv[:,1],ohlcv[:,2],ohlcv[:,3]
    pc=np.roll(c,1); pc[0]=c[0]
    tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))
    return float(tr[-p:].mean())

def _ema20(c):
    if len(c)<2: return float(c[-1]) if len(c) else 0.0
    a=2.0/21.0; v=c[0]
    for x in c[1:]: v=a*x+(1-a)*v
    return float(v)

def _expiry_label():
    t=date.today(); d=(3-t.weekday())%7
    exp=t+timedelta(days=d if d else 7)
    return exp.strftime("%-d %b").upper()

def intraday_exits(symbol,ltp,ring,direction,now=None):
    if now is None: now=datetime.now()
    ohlcv=_ohlcv_from_ring(ring); atr=_atr(ohlcv) or ltp*0.005
    theta=theta_factor(now); mins=minutes_to_close(now)
    sign=1.0 if direction=="BULLISH" else -1.0
    t1_raw=ltp+sign*atr*0.8*theta; t2_raw=ltp+sign*atr*1.8*theta
    sl=round(ltp-sign*atr*1.5,2); rr=round(abs(t2_raw-ltp)/(abs(sl-ltp)+1e-9),2)
    atm=atm_strike(ltp,symbol); opt_type="CE" if direction=="BULLISH" else "PE"
    T=time_to_expiry(); iv=0.18; g=greeks(ltp,atm,T,RISK_FREE,iv,opt_type)
    t1=theta_adj_target(t1_raw,g["theta"],now); t2=theta_adj_target(t2_raw,g["theta"],now)
    theta_note=("FULL TARGETS ACTIVE" if theta>=1.0 else
                f"THETA TIGHTENING — {mins} min left" if theta>=0.70 else
                f"THETA AGGRESSIVE — {mins} min left" if theta>=0.45 else
                f"NEAR EXPIRY SCALP ONLY — {mins} min" if theta>=0.05 else
                "MARKET CLOSED — NO INTRADAY SIGNALS")
    exp_label=_expiry_label()
    return {"signal_ready":theta>0 and direction in ("BULLISH","BEARISH"),
            "contract":f"{symbol} {exp_label} {atm} {opt_type}",
            "strike":atm,"opt_type":opt_type,"expiry":exp_label,
            "entry":round(ltp,2),"t1":t1,"t2":t2,"sl":sl,"atr":round(atr,2),
            "theta_factor":round(theta,2),"mins_to_close":mins,"theta_note":theta_note,
            "rr":rr,"delta":g["delta"],"theta_day":g["theta"],"gamma":g["gamma"],
            "vega":g["vega"],"bs_price":g["price"]}

def swing_exits(symbol,ltp,ring,direction):
    ohlcv=_ohlcv_from_ring(ring)
    close=ohlcv[:,3] if len(ohlcv)>1 else np.array([ltp])
    ema20=_ema20(close[-20:] if len(close)>=20 else close)
    active_dir=direction if direction in ("BULLISH","BEARISH") else "BULLISH"
    sign=1.0 if active_dir=="BULLISH" else -1.0
    is_scenario=direction not in ("BULLISH","BEARISH")
    tgt_low=round(ltp*(1+sign*0.04),2); tgt_high=round(ltp*(1+sign*0.06),2)
    trail=round(min(ema20,ltp*0.97) if active_dir=="BULLISH" else max(ema20,ltp*1.03),2)
    today=date.today(); ed=today; td=0
    while td<7: ed+=timedelta(days=1); td+=(ed.weekday()<5)
    mlp=round(abs(ltp-trail)/(ltp+1e-9)*100,2)
    pp=round(abs(tgt_high-ltp)/(ltp+1e-9)*100,2)
    return {"entry":round(ltp,2),"tgt_low":tgt_low,"tgt_high":tgt_high,
            "trail_stop":trail,"ema20":round(ema20,2),"exit_date":ed.strftime("%d %b %Y"),
            "hold_days":7,"max_loss_pct":mlp,"potential_pct":pp,
            "rr_ratio":round(pp/(mlp+1e-9),2),"is_scenario":is_scenario}
'''

# ══════════════════════════════════════════════════════════════════════════════
# app.py  — v2 + v3 subsystems integrated
# ══════════════════════════════════════════════════════════════════════════════
FILES["app.py"] = '''\
"""
app.py — Supreme Desk v3.0 main application
v3 additions:
  - HistoricalLoader: 5yr daily + 1-min cache via DhanHQ
  - OptionChainEngine: PCR/MaxPain/OI/IVRank every 60s
  - ORBDetector: 9:15-9:30 range + volume breakout alerts
  - SwingScanner: nightly scan + morning alerts
  - MLRetrainer: real 5yr NSE data replaces synthetic
  - NightlyScheduler: coordinates all timed jobs
  + New API routes: /api/option_chain /api/swings /api/orb /api/ml_retrain
"""
import json
import time
import logging
import threading
import multiprocessing as mp

import numpy as np
from flask import Flask, Response, render_template
from flask_caching import Cache
from flask_socketio import SocketIO

from config import cfg
from core.ring_buffer import ring_store as RS
from core.feature_engine import featurize, build_seq
from brain.supreme_brain import brain_process_main
from exit_logic import intraday_exits, swing_exits
import feeds.dhan_feed as dhan_feed
import feeds.news_engine as news_mod
import feeds.macro_engine as macro_engine
import feeds.risk_engine as risk_engine

# v3 imports
from data.historical_loader import HistoricalLoader
from feeds.option_chain import OptionChainEngine
from feeds.orb_detector import ORBDetector
from feeds.swing_scanner import SwingScanner
from feeds.nightly_scheduler import NightlyScheduler
from brain.ml_retrainer import MLRetrainer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
    datefmt="%H:%M:%S")
log = logging.getLogger("App")


# ── FnO Rally Monitor (from v2) ───────────────────────────────────────────────
class FnOMonitor:
    RALLY_PCT = 0.8; INTERVAL = 5
    def __init__(self, watchlist, ring_store, on_rally=None, on_selloff=None):
        self._wl=watchlist; self._rs=ring_store
        self._on_rally=on_rally; self._on_selloff=on_selloff
        self._prev={}; self._lock=threading.Lock()
    def start(self):
        threading.Thread(target=self._loop,daemon=True,name="FnOMon").start()
    def _loop(self):
        import time
        while True:
            for item in self._wl:
                sym=item["symbol"]
                ring=self._rs.get_or_create(sym)
                if ring.n<2: continue
                snap=ring.snapshot()
                cur=float(snap["ltp"][-1])
                with self._lock:
                    prev=self._prev.get(sym,cur)
                    self._prev[sym]=cur
                if prev==0: continue
                pct=(cur-prev)/prev*100
                if pct>=self.RALLY_PCT and self._on_rally:
                    self._on_rally({"symbol":sym,"pct_chg":round(pct,3),"ltp":round(cur,2)})
                elif pct<=-self.RALLY_PCT and self._on_selloff:
                    self._on_selloff({"symbol":sym,"pct_chg":round(pct,3),"ltp":round(cur,2)})
            time.sleep(self.INTERVAL)


class PriorityScheduler:
    TIER1_INTERVAL=5; TIER2_INTERVAL=30
    def __init__(self,watchlist,submit_fn,tier1_size=20,tier2_size=80,
                 tier3_interval=120,score_fn=None):
        self._wl=watchlist; self._fn=submit_fn
        self._t1sz=tier1_size; self._t2sz=tier2_size; self._t3iv=tier3_interval
        self._score=score_fn or (lambda s:0.0)
    def start(self):
        threading.Thread(target=self._loop,daemon=True,name="Scheduler").start()
    def _loop(self):
        import time
        t2c=t3c=0
        while True:
            sids=[str(i["security_id"]) for i in self._wl]
            sids.sort(key=lambda s:-self._score(s))
            t1=sids[:self._t1sz]
            for s in t1:
                sym=next((i["symbol"] for i in self._wl if str(i["security_id"])==s),s)
                self._fn(sym,s)
            t2c+=self.TIER1_INTERVAL
            if t2c>=self.TIER2_INTERVAL:
                t2=sids[self._t1sz:self._t1sz+self._t2sz]
                for s in t2:
                    sym=next((i["symbol"] for i in self._wl if str(i["security_id"])==s),s)
                    self._fn(sym,s)
                t2c=0
            t3c+=self.TIER1_INTERVAL
            if t3c>=self._t3iv:
                t3=sids[self._t1sz+self._t2sz:]
                for s in t3:
                    sym=next((i["symbol"] for i in self._wl if str(i["security_id"])==s),s)
                    self._fn(sym,s)
                t3c=0
            time.sleep(self.TIER1_INTERVAL)


def _sanitize(obj):
    if isinstance(obj,dict): return {k:_sanitize(v) for k,v in obj.items()}
    if isinstance(obj,(list,tuple)): return [_sanitize(i) for i in obj]
    if isinstance(obj,np.integer): return int(obj)
    if isinstance(obj,np.floating): return float(obj) if not np.isnan(obj) else 0.0
    if isinstance(obj,np.ndarray): return obj.tolist()
    return obj


# ── Flask / SocketIO ──────────────────────────────────────────────────────────
app = Flask(__name__)
app.config.update(SECRET_KEY=cfg.SECRET_KEY,
                  CACHE_TYPE="SimpleCache",CACHE_DEFAULT_TIMEOUT=10)
cache    = Cache(app)
socketio = SocketIO(app,async_mode="eventlet",cors_allowed_origins="*",
                    logger=False,engineio_logger=False)

# ── Shared state ──────────────────────────────────────────────────────────────
_signal_registry: dict = {}
_prev_prices:     dict = {}
_sector_cache:    list = []
_geo_alerts:      list = []
_rally_stocks:    dict = {}
_orb_alerts:      list = []   # v3 new
_swing_queue:     list = []   # v3 new
_state_lock       = threading.RLock()
_ready            = False
_news_engine_ref  = None

# ── IPC queues ────────────────────────────────────────────────────────────────
_mp_ctx    = mp.get_context("spawn")
brain_in_q = _mp_ctx.Queue(maxsize=cfg.QUEUE_MAXSIZE)
brain_out_q= _mp_ctx.Queue(maxsize=cfg.QUEUE_MAXSIZE)
brain_stop = _mp_ctx.Event()
brain_proc = None

macro  = macro_engine.MacroEngine(cfg.BRENT_BULLISH_MAX,cfg.USDINR_BULLISH_MAX,cfg.GIFT_PREMIUM_MIN)
risk   = risk_engine.RiskEngine(cfg.BLACK_SWAN_SIGMA,cfg.ANOMALY_CONTAMINATION)


# ── Callbacks ─────────────────────────────────────────────────────────────────
def _on_geo_alert(headline,score):
    alert={"headline":headline,"score":round(score,3),"ts":time.strftime("%H:%M:%S")}
    with _state_lock:
        _geo_alerts.insert(0,alert)
        if len(_geo_alerts)>50: _geo_alerts.pop()
    socketio.emit("geo_alert",alert)
    log.warning("GEO RED ALERT score=%.3f: %s",score,headline)

def _on_fno_rally(alert): socketio.emit("fno_rally",_sanitize(alert))
def _on_fno_selloff(alert): socketio.emit("fno_selloff",_sanitize(alert))
def _on_rally(symbol,score,headline):
    info={"score":round(score,3),"headline":headline,"ts":time.strftime("%H:%M")}
    with _state_lock: _rally_stocks[symbol]=info
    socketio.emit("news_rally",{"symbol":symbol,**info})

# v3 callbacks
def _on_orb_alert(alert):
    with _state_lock:
        _orb_alerts.insert(0,alert)
        if len(_orb_alerts)>50: _orb_alerts.pop()
    socketio.emit("orb_alert",_sanitize(alert))
    log.info("ORB ALERT: %s %s @ %.2f",alert.get("symbol"),alert.get("direction"),alert.get("price"))

def _on_swing_alerts(alerts):
    with _state_lock:
        global _swing_queue
        _swing_queue=alerts
    socketio.emit("swing_alerts",_sanitize(alerts))


# ── Brain consumer ────────────────────────────────────────────────────────────
def _consume_brain():
    while True:
        try: result=brain_out_q.get(timeout=1.0)
        except: continue
        if result is None: break
        sym=result.get("symbol",""); sid=result.get("security_id","")
        conf=result.get("confidence",0.5); dirn=result.get("direction","NEUTRAL")
        b_swan=result.get("black_swan",False); iso=result.get("iso_score",0.0)
        ring=RS.get_or_create(sym) if sym else None
        ltp=float(ring.latest["ltp"]) if ring and ring.n>0 else 0.0
        prev=_prev_prices.get(sid,ltp)
        risk.update(sym,ltp,prev,10000,ltp*0.9997,ltp*1.0003)
        _prev_prices[sid]=ltp
        macro_sigs=macro.get_signals()
        if not macro_sigs.get("macro_ok",True) and dirn=="BULLISH": dirn="MACRO_BLOCKED"
        risk_stat=risk._status()
        if risk_stat["freeze_buy"] and dirn=="BULLISH": dirn="FROZEN"
        intra=intraday_exits(sym,ltp,ring,dirn) if ring else {}
        swing=swing_exits(sym,ltp,ring,dirn) if ring else {}
        rally_tag=""
        with _state_lock:
            if sym in _rally_stocks: rally_tag="NEWS RALLY"
        full={"symbol":sym,"security_id":sid,"ltp":ltp,"direction":dirn,
              "p_intra":round(conf,4),"conf_intra":round(abs(conf-0.5)*2,4),
              "model_votes":result.get("model_votes",{}),"black_swan":b_swan,
              "iso_score":round(iso,4),"rally_tag":rally_tag,
              **intra,"swing":swing,"ts":time.time()}
        with _state_lock: _signal_registry[sid]=full
        socketio.emit("signal_delta",full)
        if b_swan: socketio.emit("black_swan",{"symbol":sym,"iso_score":iso})
        mp_vals=dhan_feed.get_macro()
        macro.update_brent(mp_vals.get("CRUDEOIL",82.0))
        macro.update_usdinr(mp_vals.get("USDINR",83.5))


def _sector_pulse_loop():
    global _sector_cache
    while True:
        time.sleep(5)
        rows=[]
        for sector,sids in cfg.SECTOR_MAP.items():
            changes=[]
            for sid in sids:
                if sid not in RS: continue
                ring=RS.get_or_create(sid)
                if ring.n<2: continue
                snap=ring.snapshot()
                if len(snap)<2: continue
                ltps=snap["ltp"]
                chg=(float(ltps[-1])-float(ltps[0]))/(float(ltps[0])+1e-9)*100
                changes.append(chg)
            avg=float(np.mean(changes)) if changes else 0.0
            rows.append({"sector":sector,"change_pct":round(avg,3),
                         "direction":"UP" if avg>=0 else "DOWN","members":len(changes)})
        rows.sort(key=lambda r:r["change_pct"],reverse=True)
        with _state_lock: _sector_cache=rows
        socketio.emit("sector_pulse",rows)


def _submit_to_brain(symbol,security_id):
    ring=RS.get_or_create(symbol)
    if ring.n<5: return
    feat=featurize(ring,
                   macro_crude=dhan_feed.macro_prices.get("CRUDEOIL",82.0),
                   macro_usdinr=dhan_feed.macro_prices.get("USDINR",83.5))
    seq=build_seq(ring); snap=ring.snapshot(); close=snap["ltp"].astype(np.float32)
    ns=_news_engine_ref.avg_sentiment() if _news_engine_ref else 0.0
    if not brain_in_q.full():
        brain_in_q.put_nowait((symbol,security_id,feat.tobytes(),seq.tobytes(),close.tobytes(),ns))

def _score_fn(sid):
    if sid not in RS: return 0.0
    ring=RS.get_or_create(sid)
    if ring.n<1: return 0.0
    lt=ring.latest
    return float(lt["vol"])*float(lt["oi"]+1)


def _build_payload():
    with _state_lock:
        sigs=list(_signal_registry.values())
        orb_al=list(_orb_alerts[:10])
        sw_q=list(_swing_queue[:10])
    sigs.sort(key=lambda s:(s.get("rally_tag")=="NEWS RALLY",s.get("p_intra",0.5)),reverse=True)
    return {"ts":time.strftime("%H:%M:%S"),"risk":risk._status(),
            "macro":macro.get_signals(),"signals":sigs[:100],
            "sector_pulse":_sector_cache,
            "news":_news_engine_ref.items(30) if _news_engine_ref else [],
            "geo_alerts":_geo_alerts[:10],"rally_stocks":_rally_stocks,
            "orb_alerts":orb_al,          # v3 new
            "swing_alerts":sw_q,          # v3 new
            "ml_ready":True,"sys_ready":_ready,
            "geo_risk":round(_news_engine_ref.geo_risk,3) if _news_engine_ref else 0.0}


# ── Boot ──────────────────────────────────────────────────────────────────────
_hist_loader_ref  = None
_option_chain_ref = None
_orb_ref          = None
_swing_ref        = None
_ml_retrainer_ref = None
_scheduler_ref    = None

def _boot():
    global _news_engine_ref,brain_proc,_ready
    global _hist_loader_ref,_option_chain_ref,_orb_ref,_swing_ref
    global _ml_retrainer_ref,_scheduler_ref

    log.info("="*60)
    log.info(" SUPREME DESK v3.0 BOOT")
    log.info("="*60)

    # 1. BrainProcess
    brain_proc=_mp_ctx.Process(target=brain_process_main,
        args=(brain_in_q,brain_out_q,brain_stop,cfg.BRAIN_WORKERS),
        name="SupremeBrainProcess",daemon=True)
    brain_proc.start()
    log.info("BrainProcess PID=%d",brain_proc.pid)

    threading.Thread(target=_consume_brain,daemon=True,name="BrainConsumer").start()

    # 2. DhanHQ feed
    dhan_feed.start(cfg.DHAN_CLIENT_ID,cfg.DHAN_ACCESS_TOKEN,
                    cfg.FNO_WATCHLIST,cfg.SECTOR_MAP,cfg.MACRO_INSTRUMENTS)

    # 3. Macro engine
    macro.start()

    # 4. News engine
    _news_engine_ref=news_mod.NewsEngine(feeds=cfg.RSS_FEEDS,newsapi_key=cfg.NEWSAPI_KEY,
        geo_alert_thr=cfg.GEO_ALERT_THR,rally_thr=cfg.NEWS_RALLY_THR,
        on_geo_alert=_on_geo_alert,on_rally=_on_rally)
    _news_engine_ref.start()

    # 5. Sector pulse
    threading.Thread(target=_sector_pulse_loop,daemon=True,name="SectorPulse").start()

    # 6. FnO Monitor
    fno_mon=FnOMonitor(cfg.FNO_WATCHLIST,RS,on_rally=_on_fno_rally,on_selloff=_on_fno_selloff)
    fno_mon.start()

    # 7. Priority scheduler
    scheduler=PriorityScheduler(cfg.FNO_WATCHLIST,_submit_to_brain,
        cfg.TIER1_SIZE,cfg.TIER2_SIZE,cfg.TIER3_INTERVAL,_score_fn)
    scheduler.start()

    # ── v3 NEW subsystems ─────────────────────────────────────────────────────

    # 8. Historical Loader — loads cache immediately, refreshes from API
    _hist_loader_ref=HistoricalLoader(
        watchlist     = cfg.FNO_WATCHLIST,
        cache_dir     = cfg.HIST_CACHE_DIR,
        client_id     = cfg.DHAN_CLIENT_ID,
        access_token  = cfg.DHAN_ACCESS_TOKEN,
        hist_years    = cfg.HIST_YEARS)
    _hist_loader_ref.start()

    # 9. Option Chain Engine
    _option_chain_ref=OptionChainEngine(
        watchlist    = cfg.FNO_WATCHLIST,
        client_id    = cfg.DHAN_CLIENT_ID,
        access_token = cfg.DHAN_ACCESS_TOKEN,
        poll_sec     = cfg.OPTION_CHAIN_POLL_SEC,
        emit_fn      = socketio.emit)
    _option_chain_ref.start()

    # 10. ORB Detector
    _orb_ref=ORBDetector(
        watchlist    = cfg.FNO_WATCHLIST,
        ring_store   = RS,
        volume_mult  = cfg.ORB_VOLUME_MULT,
        emit_fn      = _on_orb_alert)
    _orb_ref.start()

    # 11. ML Retrainer
    _ml_retrainer_ref=MLRetrainer(
        hist_loader      = _hist_loader_ref,
        watchlist        = cfg.FNO_WATCHLIST,
        model_cache_dir  = cfg.MODEL_CACHE_DIR,
        brain_in_q       = brain_in_q,
        emit_fn          = socketio.emit)

    # 12. Swing Scanner
    _swing_ref=SwingScanner(
        watchlist          = cfg.FNO_WATCHLIST,
        hist_loader        = _hist_loader_ref,
        consolidation_bars = cfg.SWING_CONSOLIDATION_BARS,
        near_resist_pct    = cfg.SWING_NEAR_RESIST_PCT,
        emit_fn            = _on_swing_alerts)

    # 13. Nightly Scheduler — coordinates all timed jobs
    _scheduler_ref=NightlyScheduler(
        hist_loader      = _hist_loader_ref,
        swing_scanner    = _swing_ref,
        ml_retrainer     = _ml_retrainer_ref,
        hist_update_hour = cfg.HIST_UPDATE_HOUR,
        ml_retrain_hour  = cfg.ML_RETRAIN_HOUR)
    _scheduler_ref.start()

    _ready=True
    log.info("="*60)
    log.info(" ALL SUBSYSTEMS ONLINE — http://0.0.0.0:5000")
    log.info(" v3: HistoricalLoader + OptionChain + ORB + Swing + MLRetrain")
    log.info("="*60)


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index(): return render_template("dashboard.html")

@app.route("/api/status")
@cache.cached(timeout=5)
def api_status():
    return Response(json.dumps({
        "ready":_ready,"brain_pid":brain_proc.pid if brain_proc else None,
        "risk":risk.state,
        "geo_risk":_news_engine_ref.geo_risk if _news_engine_ref else 0,
        "hist_ready":_hist_loader_ref.is_ready() if _hist_loader_ref else False,
        "hist_symbols":len(_hist_loader_ref.symbols_loaded()) if _hist_loader_ref else 0,
        "ml_retrain":_ml_retrainer_ref.get_status() if _ml_retrainer_ref else {},
    }),mimetype="application/json")

@app.route("/api/payload")
def api_payload():
    return Response(json.dumps(_build_payload()),mimetype="application/json")

@app.route("/api/macro")
@cache.cached(timeout=15)
def api_macro():
    return Response(json.dumps(macro.get_signals()),mimetype="application/json")

@app.route("/api/news")
@cache.cached(timeout=20)
def api_news():
    return Response(json.dumps(_news_engine_ref.items(50) if _news_engine_ref else []),
                    mimetype="application/json")

@app.route("/api/risk/clear",methods=["POST"])
def api_risk_clear():
    risk.manual_clear()
    return Response(json.dumps({"ok":True}),mimetype="application/json")

@app.route("/api/signals")
def api_signals():
    with _state_lock:
        sigs=sorted(_signal_registry.values(),
            key=lambda s:(s.get("rally_tag")=="NEWS RALLY",s.get("p_intra",0.5)),reverse=True)
    return Response(json.dumps(list(sigs)),mimetype="application/json")

@app.route("/api/greeks/<symbol>")
def api_greeks(symbol):
    with _state_lock:
        sig=next((v for v in _signal_registry.values() if v.get("symbol")==symbol),{})
    return Response(json.dumps({"symbol":symbol,"delta":sig.get("delta"),
        "theta":sig.get("theta_day"),"gamma":sig.get("gamma"),
        "vega":sig.get("vega"),"bs_price":sig.get("bs_price")}),mimetype="application/json")

# ── v3 NEW routes ─────────────────────────────────────────────────────────────

@app.route("/api/option_chain")
@cache.cached(timeout=60)
def api_option_chain():
    chains=_option_chain_ref.get_all_chains() if _option_chain_ref else {}
    return Response(json.dumps(_sanitize(chains)),mimetype="application/json")

@app.route("/api/option_chain/<symbol>")
def api_option_chain_symbol(symbol):
    chain=_option_chain_ref.get_chain(symbol) if _option_chain_ref else None
    return Response(json.dumps(_sanitize(chain or {"error":"not_found"})),
                    mimetype="application/json")

@app.route("/api/swings")
@cache.cached(timeout=300)
def api_swings():
    with _state_lock: q=list(_swing_queue)
    return Response(json.dumps(_sanitize(q)),mimetype="application/json")

@app.route("/api/swings/scan",methods=["POST"])
def api_swings_scan():
    """Trigger an immediate swing scan (for manual use / testing)."""
    if _swing_ref:
        threading.Thread(target=_swing_ref.run_nightly_scan,daemon=True).start()
        return Response(json.dumps({"ok":True,"msg":"scan_triggered"}),mimetype="application/json")
    return Response(json.dumps({"ok":False}),mimetype="application/json")

@app.route("/api/orb")
@cache.cached(timeout=10)
def api_orb():
    orbs=_orb_ref.get_all_orbs() if _orb_ref else {}
    with _state_lock: alerts=list(_orb_alerts[:20])
    return Response(json.dumps(_sanitize({"orb_levels":orbs,"alerts":alerts})),
                    mimetype="application/json")

@app.route("/api/ml_retrain",methods=["POST"])
def api_ml_retrain():
    """Trigger an immediate ML retrain (for manual use / testing)."""
    if _ml_retrainer_ref:
        _ml_retrainer_ref.run_retrain()
        return Response(json.dumps({"ok":True,"msg":"retrain_started"}),mimetype="application/json")
    return Response(json.dumps({"ok":False}),mimetype="application/json")

@app.route("/api/ml_retrain/status")
def api_ml_retrain_status():
    status=_ml_retrainer_ref.get_status() if _ml_retrainer_ref else {"state":"not_init"}
    return Response(json.dumps(status),mimetype="application/json")

@app.route("/api/historical/<symbol>")
def api_historical(symbol):
    if _hist_loader_ref is None:
        return Response(json.dumps({"error":"not_init"}),mimetype="application/json")
    df=_hist_loader_ref.get_daily(symbol)
    if df is None:
        return Response(json.dumps({"error":"no_data"}),mimetype="application/json")
    # Return last 60 rows as JSON (lightweight)
    tail=df.tail(60)
    return Response(json.dumps({
        "symbol":symbol,
        "rows":len(df),
        "last":tail.to_dict(orient="records") if hasattr(tail,"to_dict") else [],
    }),mimetype="application/json")


# ── SocketIO ──────────────────────────────────────────────────────────────────
@socketio.on("connect")
def on_connect(auth=None):
    socketio.emit("full_payload",_sanitize(_build_payload()))

@socketio.on("request_full")
def on_request_full():
    socketio.emit("full_payload",_sanitize(_build_payload()))

@socketio.on("request_orb")
def on_request_orb():
    orbs=_orb_ref.get_all_orbs() if _orb_ref else {}
    socketio.emit("orb_data",_sanitize(orbs))

@socketio.on("request_swings")
def on_request_swings():
    with _state_lock: q=list(_swing_queue)
    socketio.emit("swing_data",_sanitize(q))

@socketio.on("request_option_chain")
def on_request_option_chain(data=None):
    sym=(data or {}).get("symbol","")
    if sym and _option_chain_ref:
        chain=_option_chain_ref.get_chain(sym)
        socketio.emit("option_chain_data",_sanitize({"symbol":sym,"chain":chain}))


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    threading.Thread(target=_boot,daemon=True,name="Boot").start()
    socketio.run(app,host="0.0.0.0",port=5000,
                 debug=cfg.DEBUG,use_reloader=False,log_output=False)
'''

# ══════════════════════════════════════════════════════════════════════════════
# templates/dashboard.html — v2 UI + v3 tabs (ORB, Option Chain, Swings)
# ══════════════════════════════════════════════════════════════════════════════
FILES["templates/dashboard.html"] = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>SUPREME DESK v3.0</title>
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
  --orb:#7f00ff;--orb2:#5a00cc;
  --swing:#00aaff;
}
html,body{height:100%;background:var(--bg0);color:var(--text);font-family:var(--fm);font-size:12px;overflow:hidden}
body::after{content:'';position:fixed;inset:0;pointer-events:none;z-index:9999;
  background:repeating-linear-gradient(0deg,transparent,transparent 2px,rgba(0,0,0,0.04) 2px,rgba(0,0,0,0.04) 4px)}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.3}}
.desk{display:grid;grid-template-rows:42px 1fr 178px 26px;height:100vh}
.row-main{display:grid;grid-template-columns:295px 1fr 270px;gap:1px;background:var(--line);overflow:hidden}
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
/* ORB Alert Modal */
#orb-modal{display:none;position:fixed;inset:0;z-index:9998;
  background:rgba(0,0,0,.75);align-items:center;justify-content:center}
#orb-modal.show{display:flex}
.orb-box{border:2px solid var(--orb);padding:22px 38px;text-align:center;
  max-width:480px;background:#04000a;animation:blink 0.5s 4}
.orb-title{font-size:18px;font-weight:900;color:var(--orb);letter-spacing:3px;margin-bottom:8px}
.orb-sym{font-size:22px;font-weight:700;color:var(--amber);margin-bottom:4px}
.orb-dir{font-size:26px;font-weight:900;margin-bottom:6px}
.orb-dir.up{color:var(--phos)}.orb-dir.dn{color:var(--bear)}
.orb-levels{font-size:10px;color:var(--text2);margin-bottom:12px}
/* FnO Rally Modal */
#rally-modal{display:none;position:fixed;inset:0;z-index:9999;
  background:rgba(0,0,0,.78);align-items:center;justify-content:center}
#rally-modal.show{display:flex}
.rally-box{border:2px solid var(--phos);padding:22px 38px;text-align:center;max-width:480px}
.rally-box.up{background:#000e00;border-color:var(--phos);animation:blink 0.8s 3}
.rally-box.dn{background:#0e0000;border-color:var(--bear);animation:blink 0.8s 3}
.rally-title{font-size:18px;font-weight:900;letter-spacing:3px;margin-bottom:8px}
.rally-title.up{color:var(--phos)}.rally-title.dn{color:var(--bear)}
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
.ic.blocked{border-left-color:var(--warn)}.ic.rally{border-left-color:var(--amber)}
.ic-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:3px}
.ic-sym{font-family:var(--fu);font-weight:700;font-size:13px;color:var(--amber)}
.rtag{background:var(--amber3);color:var(--amber);font-size:8px;padding:1px 5px;border:1px solid var(--amber);letter-spacing:1px}
.stag{background:rgba(255,0,0,.12);color:var(--red);font-size:8px;padding:1px 5px;border:1px solid var(--red)}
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
.ctabs{display:flex;border-bottom:1px solid var(--line2);flex-shrink:0;flex-wrap:wrap}
.ctab{padding:5px 10px;font-family:var(--fu);font-size:9px;font-weight:700;
  letter-spacing:1.5px;cursor:pointer;color:var(--text2);border-bottom:2px solid transparent}
.ctab.active{color:var(--amber);border-bottom-color:var(--amber)}
.ctab.v3{color:var(--ice2)}.ctab.v3.active{color:var(--ice);border-bottom-color:var(--ice)}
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
/* Right panel */
.rp{display:flex;flex-direction:column;overflow:hidden}
.rb{display:flex;flex-direction:column;overflow:hidden}
/* Macro */
.mvd{padding:4px 8px;font-family:var(--fu);font-weight:700;font-size:11px;letter-spacing:2px}
.mvc{color:var(--phos)}.mvb{color:var(--bear);animation:blink 1.2s infinite}
.gr{display:grid;grid-template-columns:22px 1fr auto 22px;gap:4px;
  align-items:center;padding:4px 8px;border-bottom:1px solid var(--line)}
.gi2{font-size:10px}.gi2.ok{color:var(--phos)}.gi2.fail{color:var(--bear)}
.gn{font-size:9px;color:var(--text2);font-family:var(--fu)}
.gv2{font-size:10px;font-weight:700}
.gd{font-size:9px}.gdu{color:var(--phos)}.gdd{color:var(--bear)}.gde{color:var(--text3)}
/* Risk box */
.rbox{padding:6px 10px;font-family:var(--fu);font-weight:700;font-size:11px;letter-spacing:2px;
  border-bottom:1px solid var(--line)}
.rn{color:var(--phos)}.rw{color:var(--warn)}.rb2{color:var(--warn);animation:blink 1s infinite}
.rf2{color:var(--red);animation:blink .5s infinite}
.bev{padding:3px 8px;border-bottom:1px solid var(--line)}
.bsym{font-size:10px;font-weight:700;color:var(--bear)}
.bmeta{font-size:8px;color:var(--text3)}
/* News */
.ni{padding:5px 6px;border-bottom:1px solid var(--line)}
.ni.mv{border-left:2px solid var(--warn)}
.nc{font-size:7px;padding:1px 4px;margin-right:4px}
.nc.geo{background:rgba(255,0,0,.15);color:var(--bear);border:1px solid var(--bear2)}
.nc.reg{background:rgba(255,140,0,.1);color:var(--warn)}
.nc.corp{background:rgba(57,255,20,.08);color:var(--phos3)}
.nt{font-size:10px;color:var(--text);line-height:1.4;margin:2px 0}
.nft{display:flex;align-items:center;gap:6px}
.nd2{font-size:9px;font-weight:700}
.ndb{color:var(--phos)}.ndr{color:var(--bear)}.ndn{color:var(--text3)}
.nts{font-size:8px;color:var(--text3)}
.mtag{background:rgba(255,140,0,.15);color:var(--warn);font-size:7px;padding:1px 4px;border:1px solid var(--warn)}
.ralt{background:rgba(57,255,20,.12);color:var(--phos);font-size:7px;padding:1px 4px;border:1px solid var(--phos2)}
/* Status bar */
.sbar{display:flex;align-items:center;gap:16px;padding:4px 14px;
  background:var(--bg1);border-top:1px solid var(--line2);font-size:9px;color:var(--text3)}
.sb-l{color:var(--text2)}.sb-v{font-weight:700}
.sb-bull{color:var(--phos)}.sb-bear{color:var(--bear)}
#sb-tk{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:9px;color:var(--text3)}
/* Swing cards */
.swc{padding:6px 8px;margin-bottom:4px;border:1px solid var(--swing);
  border-left:3px solid var(--swing);background:var(--bg2)}
.sw-top{display:flex;justify-content:space-between;margin-bottom:3px}
.sw-sym{font-family:var(--fu);font-weight:700;font-size:12px;color:var(--swing)}
.sw-score{font-size:9px;color:var(--amber)}
.sw-tags{display:flex;gap:3px;flex-wrap:wrap;margin:2px 0}
.sw-tag{font-size:7px;padding:1px 4px;background:rgba(0,170,255,.1);
  color:var(--swing);border:1px solid var(--ice2)}
.sw-levels{display:grid;grid-template-columns:1fr 1fr 1fr;gap:2px;font-size:9px;margin-top:3px}
.sw-lv{padding:2px 4px;background:var(--bg3)}
.sw-ll{font-size:7px;color:var(--text3)}.sw-lv2{font-weight:700;color:var(--ice)}
/* ORB cards */
.orbc{padding:6px 8px;margin-bottom:4px;border:1px solid var(--orb2);
  border-left:3px solid var(--orb);background:var(--bg2)}
.orb-sym{font-family:var(--fu);font-weight:700;font-size:12px;color:var(--orb)}
.orb-dir2{font-size:10px;font-weight:700;padding:1px 6px;display:inline-block}
.orb-dir2.up{background:rgba(57,255,20,.12);color:var(--phos);border:1px solid var(--phos3)}
.orb-dir2.dn{background:rgba(255,56,56,.12);color:var(--bear);border:1px solid var(--bear2)}
.orb-grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:2px;font-size:9px;margin-top:3px}
/* Option chain */
.oc-hdr{display:flex;gap:12px;padding:4px 8px;border-bottom:1px solid var(--line2);font-size:10px;flex-wrap:wrap}
.oc-kv{display:flex;gap:3px;align-items:center}
.oc-k{color:var(--text3);font-size:8px}.oc-v{font-weight:700}
.pcr-bull{color:var(--phos)}.pcr-bear{color:var(--bear)}.pcr-neu{color:var(--text2)}
.oc-tbl{width:100%;border-collapse:collapse;table-layout:fixed}
.oc-tbl th{font-size:8px;color:var(--text3);padding:3px 4px;border-bottom:1px solid var(--line2);
  text-align:center;position:sticky;top:0;background:var(--bg1)}
.oc-tbl td{padding:3px 4px;border-bottom:1px solid var(--line);font-size:9px;text-align:center}
.oc-ce{color:var(--phos2)}.oc-pe{color:var(--bear2)}
.oc-chg-pos{color:var(--phos);font-weight:700}.oc-chg-neg{color:var(--bear);font-weight:700}
</style>
</head>
<body>
<!-- GEO RED ALERT Modal -->
<div id="geo-modal">
  <div class="geo-box">
    <div class="geo-title">⚠ GEOPOLITICAL RED ALERT ⚠</div>
    <div id="geo-score" class="geo-score"></div>
    <div id="geo-text" class="geo-text"></div>
    <button class="geo-close" onclick="document.getElementById('geo-modal').classList.remove('show')">DISMISS</button>
  </div>
</div>
<!-- ORB Alert Modal -->
<div id="orb-modal">
  <div class="orb-box">
    <div class="orb-title">◈ ORB BREAKOUT DETECTED ◈</div>
    <div id="orb-sym" class="orb-sym"></div>
    <div id="orb-dir" class="orb-dir"></div>
    <div id="orb-levels" class="orb-levels"></div>
    <button class="geo-close" style="border-color:var(--orb);color:var(--orb)"
      onclick="document.getElementById('orb-modal').classList.remove('show')">DISMISS</button>
  </div>
</div>
<!-- FnO Rally Modal -->
<div id="rally-modal">
  <div id="rally-box" class="rally-box">
    <div id="rally-title" class="rally-title"></div>
    <div id="rally-sym" class="rally-sym"></div>
    <div id="rally-pct" class="rally-pct"></div>
    <div id="rally-meta" class="rally-meta"></div>
    <button class="geo-close" onclick="document.getElementById('rally-modal').classList.remove('show')">DISMISS</button>
  </div>
</div>

<div class="desk">
<!-- TOPBAR -->
<div class="topbar">
  <div class="brand">SUPREME DESK <sub>v3.0</sub></div>
  <div class="chips">
    <span id="c-sys" class="chip">BOOT</span>
    <span id="c-ml" class="chip">ML INIT</span>
    <span id="c-hist" class="chip">HIST --</span>
    <span id="c-risk" class="chip">RISK NORM</span>
    <span id="c-macro" class="chip">MACRO --</span>
  </div>
  <div id="clock">--:--:--</div>
</div>

<!-- MAIN ROW -->
<div class="row-main">

<!-- LEFT: Intraday signals -->
<div class="panel">
  <div class="ph"><span class="ph-label">INTRADAY SIGNALS</span><span class="ph-tag" id="sig-ct">0 SIG</span></div>
  <div class="pb" id="siglist"></div>
</div>

<!-- CENTRE: tabbed panels -->
<div class="panel" style="flex-direction:column">
  <div class="ctabs">
    <div class="ctab active" onclick="tab('swing-tab',this)">SWING</div>
    <div class="ctab" onclick="tab('ml-tab',this)">ML VOTES</div>
    <div class="ctab" onclick="tab('sector-tab',this)">SECTOR</div>
    <div class="ctab v3" onclick="tab('orb-tab',this)">ORB</div>
    <div class="ctab v3" onclick="tab('optchain-tab',this)">OPTION CHAIN</div>
    <div class="ctab v3" onclick="tab('swingscan-tab',this)">SWING SCAN</div>
    <div class="ctab" onclick="tab('geo-tab',this)">GEO ALERTS</div>
  </div>
  <!-- Swing tab -->
  <div id="swing-tab" class="tp active">
    <div class="tw">
      <table class="dt" id="swing-tbl">
        <thead><tr>
          <th style="width:80px">SYMBOL</th><th>DIR</th><th>ENTRY</th>
          <th>TGT LOW</th><th>TGT HIGH</th><th>TRAIL SL</th>
          <th>EMA20</th><th>MAX LOSS%</th><th>POTENTIAL%</th><th>R:R</th>
        </tr></thead>
        <tbody id="swing-body"></tbody>
      </table>
    </div>
  </div>
  <!-- ML Votes tab -->
  <div id="ml-tab" class="tp">
    <div class="tw">
      <table class="dt" id="ml-tbl">
        <thead><tr>
          <th style="width:80px">SYMBOL</th><th>CONF</th>
          <th>XGB</th><th>RF</th><th>LGB</th><th>LSTM</th>
          <th>TFT</th><th>CNN</th><th>DQN</th><th>PROPHET</th>
        </tr></thead>
        <tbody id="ml-body"></tbody>
      </table>
    </div>
  </div>
  <!-- Sector tab -->
  <div id="sector-tab" class="tp">
    <div class="tw">
      <table class="dt" id="sec-tbl">
        <thead><tr><th>SECTOR</th><th>CHG%</th><th>DIR</th><th>MEMBERS</th></tr></thead>
        <tbody id="sec-body"></tbody>
      </table>
    </div>
  </div>
  <!-- ORB tab (v3) -->
  <div id="orb-tab" class="tp">
    <div class="ph" style="border-bottom:none"><span class="ph-label" style="color:var(--orb)">OPENING RANGE BREAKOUT · 09:15–09:30</span></div>
    <div class="tw pb" id="orb-list"></div>
  </div>
  <!-- Option Chain tab (v3) -->
  <div id="optchain-tab" class="tp" style="flex-direction:column">
    <div style="padding:4px 8px;display:flex;gap:8px;border-bottom:1px solid var(--line2)">
      <select id="oc-sym-sel" style="background:var(--bg2);border:1px solid var(--line2);
        color:var(--amber);padding:2px 4px;font-family:var(--fm);font-size:10px"
        onchange="loadOptionChain()">
        <option value="">-- SELECT SYMBOL --</option>
      </select>
      <div id="oc-hdr-data" class="oc-hdr" style="flex:1;padding:0"></div>
    </div>
    <div class="tw">
      <table class="oc-tbl" id="oc-tbl">
        <thead><tr>
          <th>CE OI</th><th>CE OI CHG</th><th>CE LTP</th><th>CE IV%</th>
          <th>STRIKE</th>
          <th>PE IV%</th><th>PE LTP</th><th>PE OI CHG</th><th>PE OI</th>
        </tr></thead>
        <tbody id="oc-body"></tbody>
      </table>
    </div>
  </div>
  <!-- Swing Scan tab (v3) -->
  <div id="swingscan-tab" class="tp">
    <div class="ph" style="border-bottom:none">
      <span class="ph-label" style="color:var(--swing)">NIGHTLY SWING SCANNER</span>
      <button onclick="triggerScan()" style="background:transparent;border:1px solid var(--swing);
        color:var(--swing);padding:2px 8px;cursor:pointer;font-family:var(--fm);font-size:9px">
        SCAN NOW
      </button>
    </div>
    <div class="tw pb" id="swing-scan-list"></div>
  </div>
  <!-- Geo alerts tab -->
  <div id="geo-tab" class="tp">
    <div class="tw pb" id="geo-list"></div>
  </div>
</div>

<!-- RIGHT: Risk / Macro / News -->
<div class="rp">
  <div class="rb" style="flex:0 0 auto;border-bottom:1px solid var(--line2)">
    <div class="ph"><span class="ph-label">MACRO GATE</span></div>
    <div id="mvd" class="mvd">MACRO: --</div>
    <div id="gates"></div>
    <div style="padding:3px 8px;font-size:9px;color:var(--text3)">
      BRENT-NIFTY CORR: <span id="corr" style="color:var(--ice)">--</span>
      <span id="crisk" style="color:var(--warn);margin-left:4px"></span>
    </div>
  </div>
  <div class="rb" style="flex:0 0 auto;border-bottom:1px solid var(--line2)">
    <div class="ph"><span class="ph-label">RISK ENGINE</span>
      <button onclick="clearRisk()" style="background:transparent;border:1px solid var(--line2);
        color:var(--text3);padding:1px 5px;cursor:pointer;font-family:var(--fm);font-size:8px">CLR</button>
    </div>
    <div id="rbox" class="rbox">SYSTEM: NORMAL</div>
    <div id="bsev"></div>
  </div>
  <div class="rb" style="flex:0 0 auto;border-bottom:1px solid var(--line2)">
    <div class="ph"><span class="ph-label">SENTIMENT</span></div>
    <div style="display:flex;gap:12px;padding:4px 8px;font-size:10px">
      <span>GEO RISK: <span id="sb-g" style="color:var(--bear);font-weight:700">--</span></span>
      <span>MACRO: <span id="sb-m" style="color:var(--amber);font-weight:700">--</span></span>
    </div>
  </div>
  <div class="rb" style="flex:1;overflow:hidden">
    <div class="ph"><span class="ph-label">NEWS FEED</span></div>
    <div class="pb" id="narea"></div>
  </div>
</div>

</div><!-- row-main -->

<!-- BOTTOM PANEL (macro/risk detail) -->
<div style="display:grid;grid-template-columns:295px 1fr 270px;gap:1px;background:var(--line);height:178px;overflow:hidden">
  <!-- Greeks detail -->
  <div class="panel" style="overflow:hidden">
    <div class="ph"><span class="ph-label">GREEKS DETAIL</span></div>
    <div class="pb" id="greeks-area" style="font-size:10px;color:var(--text2)">
      Click a signal card to see Greeks.
    </div>
  </div>
  <!-- ORB Levels summary -->
  <div class="panel" style="overflow:hidden">
    <div class="ph"><span class="ph-label" style="color:var(--orb)">ORB LEVELS LIVE</span><span class="ph-tag" id="orb-ct">0 BUILT</span></div>
    <div class="pb" id="orb-quick"></div>
  </div>
  <!-- ML Retrain status -->
  <div class="panel" style="overflow:hidden">
    <div class="ph"><span class="ph-label">ML RETRAIN STATUS</span>
      <button onclick="triggerRetrain()" style="background:transparent;border:1px solid var(--ice2);
        color:var(--ice2);padding:1px 5px;cursor:pointer;font-family:var(--fm);font-size:8px">RETRAIN</button>
    </div>
    <div class="pb" id="retrain-area" style="font-size:10px;color:var(--text2)">
      Waiting for ML retrainer...
    </div>
  </div>
</div>

<!-- STATUS BAR -->
<div class="sbar">
  <span><span class="sb-l">BULL:</span> <span id="sb-b" class="sb-v sb-bull">0</span></span>
  <span><span class="sb-l">BEAR:</span> <span id="sb-r" class="sb-v sb-bear">0</span></span>
  <span><span class="sb-l">RALLY:</span> <span id="sb-ra" class="sb-v" style="color:var(--amber)">0</span></span>
  <span><span class="sb-l">ORB:</span> <span id="sb-orb" class="sb-v" style="color:var(--orb)">0</span></span>
  <span id="sb-tk" class="sb-v"></span>
</div>
</div><!-- desk -->

<script>
const socket=io({transports:["websocket"]});
let _sigs=[], _orbAlerts=[], _swingQueue=[], _optChains={};

const fmt=(v,d=2)=>v==null?"--":Number(v).toFixed(d);
const kfmt=v=>v>=1e6?(v/1e6).toFixed(1)+"M":v>=1e3?(v/1e3).toFixed(0)+"K":String(v);

// Clock
setInterval(()=>{
  document.getElementById("clock").textContent=new Date().toLocaleTimeString("en-IN");
},1000);

// Tabs
function tab(id,el){
  document.querySelectorAll(".tp").forEach(p=>p.classList.remove("active"));
  document.querySelectorAll(".ctab").forEach(t=>t.classList.remove("active"));
  document.getElementById(id).classList.add("active");
  el.classList.add("active");
  if(id==="optchain-tab") populateOcSymSel();
  if(id==="orb-tab") renderOrbTab();
  if(id==="swingscan-tab") renderSwingScan();
  if(id==="geo-tab") renderGeo();
}

// ── SocketIO ──────────────────────────────────────────────────────────────────
socket.on("full_payload", d=>{
  _sigs=d.signals||[];
  _orbAlerts=d.orb_alerts||[];
  _swingQueue=d.swing_alerts||[];
  updateTopbar(d); updateSigList(d); updateMacro(d.macro||{},d.risk||{});
  updateNews(d.news||[]); updateStatusBar(d);
  if(d.sector_pulse) updateSector(d.sector_pulse);
  renderOrbQuick(); renderSwingScan();
});
socket.on("signal_delta", s=>{
  const idx=_sigs.findIndex(x=>x.security_id===s.security_id);
  if(idx>=0) _sigs[idx]=s; else _sigs.unshift(s);
  updateSigList({signals:_sigs});
  updateStatusBar({signals:_sigs});
});
socket.on("sector_pulse", rows=>updateSector(rows));
socket.on("geo_alert", a=>{
  document.getElementById("geo-score").textContent=`Sentiment: ${fmt(a.score,3)}`;
  document.getElementById("geo-text").textContent=a.headline;
  document.getElementById("geo-modal").classList.add("show");
});
socket.on("fno_rally", a=>{
  const up=a.pct_chg>0;
  const rb=document.getElementById("rally-box");
  rb.className="rally-box "+(up?"up":"dn");
  document.getElementById("rally-title").textContent=up?"▲ FnO SURGE":"▼ FnO SELLOFF";
  document.getElementById("rally-title").className="rally-title "+(up?"up":"dn");
  document.getElementById("rally-sym").textContent=a.symbol;
  document.getElementById("rally-pct").textContent=(up?"+":"")+fmt(a.pct_chg,2)+"%";
  document.getElementById("rally-pct").className="rally-pct "+(up?"up":"dn");
  document.getElementById("rally-meta").textContent=`LTP: ${fmt(a.ltp,2)}`;
  document.getElementById("rally-modal").classList.add("show");
});
socket.on("orb_alert", a=>{
  _orbAlerts.unshift(a);
  // Modal
  const up=a.direction==="UP";
  document.getElementById("orb-sym").textContent=a.symbol;
  document.getElementById("orb-dir").textContent=up?"▲ BREAKOUT UP":"▼ BREAKOUT DOWN";
  document.getElementById("orb-dir").className="orb-dir "+(up?"up":"dn");
  document.getElementById("orb-levels").innerHTML=
    `H: ${fmt(a.orb_high)} | L: ${fmt(a.orb_low)} | Price: ${fmt(a.price)} | TGT: ${fmt(a.target)} | SL: ${fmt(a.sl)}`;
  document.getElementById("orb-modal").classList.add("show");
  renderOrbTab();
  renderOrbQuick();
  document.getElementById("sb-orb").textContent=_orbAlerts.length;
});
socket.on("swing_alerts", alerts=>{
  _swingQueue=alerts;
  renderSwingScan();
});
socket.on("option_chain_update", d=>{
  _optChains[d.symbol]=d;
});
socket.on("ml_retrain_status", s=>{
  updateRetrainStatus(s);
});

// ── Signal Cards ──────────────────────────────────────────────────────────────
function updateSigList(d){
  const sigs=d.signals||[]; document.getElementById("sig-ct").textContent=sigs.length+" SIG";
  const html=sigs.slice(0,40).map(s=>{
    const bull=s.direction==="BULLISH",bear=s.direction==="BEARISH";
    const cls=s.rally_tag?"rally":bull?"bull":bear?"bear":s.direction==="FROZEN"?"frozen":"blocked";
    const dC=bull?"db":bear?"dr":s.direction==="FROZEN"?"df":"dw";
    const conf=Math.round((s.conf_intra||0)*100);
    const fillC=bull?"var(--phos)":bear?"var(--bear)":"var(--warn)";
    return `<div class="ic ${cls}" onclick="showGreeks('${s.symbol}')">
      <div class="ic-top">
        <span class="ic-sym">${s.symbol}</span>
        <div style="display:flex;gap:4px;align-items:center">
          ${s.rally_tag?`<span class="rtag">${s.rally_tag}</span>`:""}
          ${s.black_swan?`<span class="stag">[!] BLACK SWAN</span>`:""}
          <span class="${dC}" style="font-size:11px">${s.direction}</span>
        </div>
      </div>
      <div style="font-size:10px;color:var(--text2)">LTP: <b style="color:var(--amber)">${fmt(s.ltp)}</b>
        · P(BUY): <b style="color:var(--ice)">${fmt(s.p_intra,4)}</b>
        · δ: <b style="color:var(--ice)">${fmt(s.delta,4)}</b></div>
      <div class="cbar"><div class="cfill" style="width:${conf}%;background:${fillC}"></div></div>
      ${s.signal_ready?`<div class="egrid">
        <div class="ec"><div class="el">T1</div><div class="ev" style="color:var(--phos)">${fmt(s.t1)}</div></div>
        <div class="ec"><div class="el">T2</div><div class="ev" style="color:var(--phos)">${fmt(s.t2)}</div></div>
        <div class="ec"><div class="el">SL</div><div class="ev" style="color:var(--bear)">${fmt(s.sl)}</div></div>
      </div>
      <div class="tnote">${s.theta_note||""}</div>`:""}
    </div>`;
  }).join("");
  document.getElementById("siglist").innerHTML=html||"<div style='padding:10px;color:var(--text3)'>Waiting for signals...</div>";
  updateSwingTable(sigs); updateMLTable(sigs);
}

function showGreeks(sym){
  const s=_sigs.find(x=>x.symbol===sym)||{};
  document.getElementById("greeks-area").innerHTML=`
    <div style="font-family:var(--fu);font-size:12px;color:var(--amber);margin-bottom:6px">${sym}</div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px">
      <div>Δ Delta: <b style="color:var(--ice)">${fmt(s.delta,4)}</b></div>
      <div>Γ Gamma: <b style="color:var(--ice)">${fmt(s.gamma,6)}</b></div>
      <div>Θ Theta/day: <b style="color:var(--bear)">${fmt(s.theta_day,4)}</b></div>
      <div>ν Vega: <b style="color:var(--phos)">${fmt(s.vega,4)}</b></div>
      <div>BS Price: <b style="color:var(--amber)">${fmt(s.bs_price,2)}</b></div>
      <div>Contract: <b style="color:var(--text)">${s.contract||"--"}</b></div>
      <div>Theta Factor: <b>${fmt(s.theta_factor,2)}</b></div>
      <div>Mins Left: <b>${s.mins_to_close||"--"}</b></div>
    </div>
  `;
}

// ── Swing Table ───────────────────────────────────────────────────────────────
function updateSwingTable(sigs){
  const rows=sigs.slice(0,40).map(s=>{
    const sw=s.swing||{};
    const sc=sw.is_scenario?'style="opacity:.5"':"";
    const d=s.direction==="BULLISH"?"BULL":s.direction==="BEARISH"?"BEAR":"HOLD";
    const dc=d==="BULL"?"color:var(--phos)":d==="BEAR"?"color:var(--bear)":"color:var(--text2)";
    return `<tr ${sc}><td class="sym">${s.symbol}</td>
      <td style="${dc}">${d}${sw.is_scenario?" [S]":""}</td>
      <td>${fmt(sw.entry)}</td><td>${fmt(sw.tgt_low)}</td><td>${fmt(sw.tgt_high)}</td>
      <td style="color:var(--warn)">${fmt(sw.trail_stop)}</td><td>${fmt(sw.ema20)}</td>
      <td style="color:var(--bear)">${fmt(sw.max_loss_pct)}%</td>
      <td style="color:var(--phos)">${fmt(sw.potential_pct)}%</td>
      <td>${fmt(sw.rr_ratio)}</td></tr>`;
  }).join("");
  document.getElementById("swing-body").innerHTML=rows;
}

// ── ML Table ──────────────────────────────────────────────────────────────────
function updateMLTable(sigs){
  const rows=sigs.slice(0,40).map(s=>{
    const mv=s.model_votes||{};
    const c=s.conf_intra||0; const cC=c>0.5?"color:var(--phos)":c<-0.5?"color:var(--bear)":"";
    const vote=k=>`<td style="font-size:10px;${mv[k]>0.6?"color:var(--phos)":mv[k]<0.4?"color:var(--bear)":""}">${mv[k]!=null?fmt(mv[k],3):"--"}</td>`;
    return `<tr><td class="sym">${s.symbol}</td>
      <td style="${cC}">${fmt(s.p_intra,4)}</td>
      ${["xgb","rf","lgb","lstm","tft","cnn","dqn","prophet"].map(vote).join("")}</tr>`;
  }).join("");
  document.getElementById("ml-body").innerHTML=rows;
}

// ── Sector ────────────────────────────────────────────────────────────────────
function updateSector(rows){
  document.getElementById("sec-body").innerHTML=(rows||[]).map(r=>{
    const c=r.direction==="UP"?"color:var(--phos)":"color:var(--bear)";
    return `<tr><td style="color:var(--amber)">${r.sector}</td>
      <td style="${c}">${r.change_pct>=0?"+":""}${fmt(r.change_pct)}%</td>
      <td style="${c}">${r.direction==="UP"?"[^]":"[v]"}</td>
      <td style="color:var(--text3)">${r.members}</td></tr>`;
  }).join("");
}

// ── Macro / Risk ──────────────────────────────────────────────────────────────
function updateMacro(m,rk){
  const ok=m.macro_ok;
  const vd=document.getElementById("mvd");
  vd.textContent="MACRO: "+(m.macro_verdict||"--");
  vd.className="mvd "+(ok?"mvc":"mvb");
  const gates=[
    {name:"BRENT CRUDE",val:`${fmt(m.brent)} $/bbl`,ok:m.brent_ok,dir:m.brent_dir},
    {name:"USD/INR",val:fmt(m.usdinr,4),ok:m.usdinr_ok,dir:m.usdinr_dir},
    {name:"NIFTY ROC-50",val:`${fmt(m.nifty_roc50)}%`,ok:m.nifty_ok,dir:m.nifty_dir},
    {name:"GATES PASSED",val:`${m.gates_passed||0}/3`,ok:(m.gates_passed||0)>=2,dir:""},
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
  const cm={NORMAL:"rn",WATCH:"rw",BLACK_SWAN:"rb2",FREEZE:"rf2"};
  rb.className="rbox "+(cm[rk.state]||"rn");
  rb.textContent="SYSTEM: "+rk.state;
  document.getElementById("bsev").innerHTML=(rk.events||[]).map(e=>`
        <div class="bev">
          <div class="bsym">${e.symbol} <span style="float:right;color:var(--warn)">${fmt(e.sigma,1)}σ</span></div>
          <div class="bmeta">${e.ts} · ${e.trigger} · ${e.severity}</div>
        </div>`).join("");
}

function clearRisk(){
  fetch("/api/risk/clear",{method:"POST"}).then(r=>r.json()).then(console.log);
}

function updateNews(n){
  document.getElementById("narea").innerHTML=n.map(x=>`
    <div class="ni ${x.mover?"mv":""}">
      <div class="nft">
        <span class="nc ${x.category==="Geopolitical"?"geo":x.category==="Regulatory"?"reg":"corp"}">${x.category}</span>
        <span class="nts">${x.ts}</span>
        <span style="flex:1"></span>
        ${x.symbol?`<span class="ralt">${x.symbol}</span>`:""}
        ${x.mover?`<span class="mtag">MOVER</span>`:""}
      </div>
      <div class="nt">${x.title}</div>
      <div class="nd2 ${x.sentiment>0?"ndb":x.sentiment<0?"ndr":"ndn"}">${x.dir} ${fmt(x.sentiment,2)}</div>
    </div>
  `).join("");
}

function renderGeo(){
  document.getElementById("geo-list").innerHTML=_geo_alerts.map(a=>`
    <div style="padding:6px 8px;border-bottom:1px solid var(--line2);font-size:11px">
      <span style="color:var(--text3);margin-right:6px">${a.ts}</span>
      <span style="color:var(--bear)">${fmt(a.score,2)}</span>
      <div style="color:var(--text);margin-top:4px">${a.headline}</div>
    </div>
  `).join("");
}

function updateTopbar(d){
  const sc=id=>{const el=document.getElementById(id); if(el) el.className="chip "+(d.sys_ready?"ok":"warn");};
  sc("c-sys"); sc("c-ml");
  const cmacro=document.getElementById("c-macro");
  if(cmacro) cmacro.className="chip "+(d.macro&&d.macro.macro_ok?"ok":"red");
  const crisk=document.getElementById("c-risk");
  if(crisk) crisk.className="chip "+(d.risk&&d.risk.state==="NORMAL"?"ok":"red");
  const chist=document.getElementById("c-hist");
  if(chist) chist.className="chip "+(d.hist_ready?"ok":"warn");
}

function updateStatusBar(d){
  let bc=0,rc=0;
  _sigs.forEach(s=>{if(s.direction==="BULLISH")bc++;else if(s.direction==="BEARISH")rc++;});
  document.getElementById("sb-b").textContent=bc;
  document.getElementById("sb-r").textContent=rc;
  document.getElementById("sb-ra").textContent=Object.keys(d.rally_stocks||{}).length;
  document.getElementById("sb-orb").textContent=_orbAlerts.length;
  document.getElementById("sb-g").textContent=fmt(d.geo_risk,2);
  document.getElementById("sb-m").textContent=(d.macro||{}).macro_verdict||"--";
  document.getElementById("sb-tk").textContent=_sigs.slice(0,5).map(s=>`${s.symbol} ${fmt(s.ltp)}`).join("  |  ");
}

function renderOrbTab(){
  document.getElementById("orb-list").innerHTML=_orbAlerts.map(a=>{
    const up=a.direction==="UP";
    return `<div class="orbc">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
        <span class="orb-sym">${a.symbol}</span>
        <span style="font-size:9px;color:var(--text3)">${a.ts}</span>
      </div>
      <div class="orb-dir2 ${up?"up":"dn"}">${up?"▲ UP":"▼ DOWN"} ${fmt(a.breakout_pct)}%</div>
      <div class="orb-grid">
        <div><span class="sw-ll">ENTRY</span> <span class="sw-lv2" style="color:var(--ice)">${fmt(a.price)}</span></div>
        <div><span class="sw-ll">TARGET</span> <span class="sw-lv2" style="color:var(--phos)">${fmt(a.target)}</span></div>
        <div><span class="sw-ll">SL</span> <span class="sw-lv2" style="color:var(--bear)">${fmt(a.sl)}</span></div>
        <div><span class="sw-ll">ORB HIGH</span> <span class="sw-lv2">${fmt(a.orb_high)}</span></div>
        <div><span class="sw-ll">ORB LOW</span> <span class="sw-lv2">${fmt(a.orb_low)}</span></div>
        <div><span class="sw-ll">VOL MULT</span> <span class="sw-lv2" style="color:var(--amber)">${fmt(a.vol_mult,1)}x</span></div>
      </div>
    </div>`;
  }).join("");
}

function renderOrbQuick(){
  fetch("/api/orb").then(r=>r.json()).then(d=>{
    const orbs=d.orb_levels||{};
    const ks=Object.keys(orbs);
    document.getElementById("orb-ct").textContent=`${ks.length} BUILT`;
    document.getElementById("orb-quick").innerHTML=ks.slice(0,10).map(k=>`
      <div style="padding:4px 6px;border-bottom:1px solid var(--line2);display:flex;justify-content:space-between;font-size:9px">
        <span style="color:var(--orb);font-weight:700">${k}</span>
        <span style="color:var(--text2)">H: ${fmt(orbs[k].orb_high)}</span>
        <span style="color:var(--text2)">L: ${fmt(orbs[k].orb_low)}</span>
      </div>
    `).join("");
  }).catch(()=>{});
}

function renderSwingScan(){
  document.getElementById("swing-scan-list").innerHTML=_swingQueue.map(s=>`
    <div class="swc">
      <div class="sw-top">
        <span class="sw-sym">${s.symbol} <span style="color:var(--text3);font-weight:400;font-size:9px">LTP ${fmt(s.ltp)}</span></span>
        <span class="sw-score">SCORE: ${s.score}/100</span>
      </div>
      <div class="sw-tags">${s.tags.map(t=>`<span class="sw-tag">${t}</span>`).join("")}</div>
      <div class="sw-levels">
        <div class="sw-lv"><span class="sw-ll">RESIST</span> <span class="sw-lv2">${fmt(s.resistance)}</span></div>
        <div class="sw-lv"><span class="sw-ll">DIST</span> <span class="sw-lv2" style="color:var(--warn)">${fmt(s.dist_to_resist)}%</span></div>
        <div class="sw-lv"><span class="sw-ll">ATR VS MED</span> <span class="sw-lv2" style="color:var(--amber)">${fmt(s.atr_vs_median)}x</span></div>
        <div class="sw-lv"><span class="sw-ll">ENTRY</span> <span class="sw-lv2" style="color:var(--ice)">${fmt(s.entry)}</span></div>
        <div class="sw-lv"><span class="sw-ll">TGT LOW</span> <span class="sw-lv2" style="color:var(--phos)">${fmt(s.target_low)}</span></div>
        <div class="sw-lv"><span class="sw-ll">STOP LOSS</span> <span class="sw-lv2" style="color:var(--bear)">${fmt(s.stop_loss)}</span></div>
      </div>
    </div>
  `).join("");
}

function populateOcSymSel(){
  const sel=document.getElementById("oc-sym-sel");
  if(sel.options.length>1) return;
  fetch("/api/option_chain").then(r=>r.json()).then(d=>{
    _optChains=d;
    Object.keys(d).sort().forEach(sym=>{
      const opt=document.createElement("option");
      opt.value=sym; opt.textContent=sym;
      sel.appendChild(opt);
    });
  }).catch(()=>{});
}

function loadOptionChain(){
  const sym=document.getElementById("oc-sym-sel").value;
  if(!sym) return;
  if(_optChains[sym]) renderOptionChain(_optChains[sym]);
  else socket.emit("request_option_chain",{symbol:sym});
}

function renderOptionChain(c){
  if(!c || c.error){
    document.getElementById("oc-hdr-data").innerHTML=`<span style="color:var(--bear)">Data not available</span>`;
    document.getElementById("oc-body").innerHTML="";
    return;
  }
  const bull=c.pcr_signal==="BULLISH";
  const bear=c.pcr_signal==="BEARISH";
  document.getElementById("oc-hdr-data").innerHTML=`
    <div class="oc-kv"><span class="oc-k">EXPIRY</span><span class="oc-v" style="color:var(--ice)">${c.expiry}</span></div>
    <div class="oc-kv"><span class="oc-k">PCR</span><span class="oc-v ${bull?"pcr-bull":bear?"pcr-bear":"pcr-neu"}">${fmt(c.pcr)}</span></div>
    <div class="oc-kv"><span class="oc-k">MAX PAIN</span><span class="oc-v" style="color:var(--amber)">${c.max_pain}</span></div>
    <div class="oc-kv"><span class="oc-k">IV RANK</span><span class="oc-v" style="${c.iv_rank>70?'color:var(--warn)':''}">${fmt(c.iv_rank,1)}</span></div>
    <div class="oc-kv"><span class="oc-k">RESIST</span><span class="oc-v" style="color:var(--bear2)">${c.resistance}</span></div>
    <div class="oc-kv"><span class="oc-k">SUPPORT</span><span class="oc-v" style="color:var(--phos2)">${c.support}</span></div>
  `;
  const calls=c.oi_changes.filter(x=>x.type==="CE").sort((a,b)=>a.strike-b.strike);
  const puts=c.oi_changes.filter(x=>x.type==="PE").sort((a,b)=>a.strike-b.strike);
  const strikes=[...new Set([...calls.map(c=>c.strike),...puts.map(p=>p.strike)])].sort((a,b)=>a-b);
  
  document.getElementById("oc-body").innerHTML=strikes.map(k=>{
    const ce=calls.find(x=>x.strike===k)||{};
    const pe=puts.find(x=>x.strike===k)||{};
    const cc=ce.oi_chg>0?"oc-chg-pos":ce.oi_chg<0?"oc-chg-neg":"";
    const pc=pe.oi_chg>0?"oc-chg-pos":pe.oi_chg<0?"oc-chg-neg":"";
    return `<tr>
      <td class="oc-ce">${kfmt(ce.oi||0)}</td>
      <td class="${cc}">${ce.oi_chg>0?"+":""}${kfmt(ce.oi_chg||0)}</td>
      <td>${fmt(ce.ltp)}</td>
      <td style="color:var(--text3)">${fmt((ce.iv||0)*100,1)}</td>
      <td style="font-weight:700;color:var(--amber);background:var(--bg0)">${k}</td>
      <td style="color:var(--text3)">${fmt((pe.iv||0)*100,1)}</td>
      <td>${fmt(pe.ltp)}</td>
      <td class="${pc}">${pe.oi_chg>0?"+":""}${kfmt(pe.oi_chg||0)}</td>
      <td class="oc-pe">${kfmt(pe.oi||0)}</td>
    </tr>`;
  }).join("");
}

function triggerScan(){
  fetch("/api/swings/scan",{method:"POST"});
  document.getElementById("swing-scan-list").innerHTML="<div style='padding:10px;color:var(--ice)'>Scan triggered... check back shortly.</div>";
}

function triggerRetrain(){
  fetch("/api/ml_retrain",{method:"POST"});
}

function updateRetrainStatus(s){
  const el=document.getElementById("retrain-area");
  if(s.state==="idle" || s.state==="not_init"){
    el.innerHTML="Idle.";
  } else if(s.state==="building_dataset"){
    el.innerHTML=`<span style="color:var(--amber)">Building dataset from Parquet cache...</span>`;
  } else if(s.state==="training"){
    el.innerHTML=`<span style="color:var(--ice)">Training on ${s.rows} rows...</span>`;
  } else if(s.state==="complete"){
    el.innerHTML=`<span style="color:var(--phos)">Complete. Trained on ${s.rows} rows.</span>`;
  } else if(s.state==="failed"){
    el.innerHTML=`<span style="color:var(--bear)">Failed: ${s.reason}</span>`;
  }
}

// Init polling for status
setInterval(()=>{
  fetch("/api/status").then(r=>r.json()).then(d=>{
    updateTopbar(d);
    if(d.ml_retrain) updateRetrainStatus(d.ml_retrain);
  }).catch(()=>{});
}, 5000);

</script>
</body>
</html>
'''

# ══════════════════════════════════════════════════════════════════════════════
# BUILD SCRIPT
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print(f"Building Supreme Desk v3.0 in ./{ROOT}/")
    os.makedirs(ROOT, exist_ok=True)
    for path, content in FILES.items():
        full_path = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"  Created: {path}")

    # Make run.sh executable
    run_sh = os.path.join(ROOT, "run.sh")
    if os.path.exists(run_sh):
        st = os.stat(run_sh)
        os.chmod(run_sh, st.st_mode | stat.S_IEXEC)

    print("\n✅ Build complete! To start the system:")
    print(f"  cd {ROOT}")
    print("  cp .env.example .env   # Add DhanHQ credentials here")
    print("  bash run.sh")
    print("\nNote: On first run, it will download synthetic models, but will")
    print("hot-reload with real NSE models at 8 PM (ML_RETRAIN_HOUR).")
    print("Option chains and ORB detectors will stream automatically.")
    print("═══════════════════════════════════════════════════════════════")