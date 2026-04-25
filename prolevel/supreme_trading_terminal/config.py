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
