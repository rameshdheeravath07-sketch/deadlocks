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
