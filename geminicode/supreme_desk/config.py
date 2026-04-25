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
    # --- Indices ---
    {"symbol": "NIFTY",     "security_id": "13",    "lot": 50,  "exchange": "NSE_FNO"},
    {"symbol": "BANKNIFTY", "security_id": "25",    "lot": 15,  "exchange": "NSE_FNO"},
    {"symbol": "FINNIFTY",  "security_id": "27",    "lot": 40,  "exchange": "NSE_FNO"},
    {"symbol": "MIDCPNIFTY","security_id": "51",    "lot": 75,  "exchange": "NSE_FNO"},
    
    # --- Banking & Finance ---
    {"symbol": "RELIANCE",  "security_id": "2475",  "lot": 250, "exchange": "NSE_FNO"},
    {"symbol": "TCS",       "security_id": "11536", "lot": 150, "exchange": "NSE_FNO"},
    {"symbol": "INFY",      "security_id": "10604", "lot": 300, "exchange": "NSE_FNO"},
    {"symbol": "HDFCBANK",  "security_id": "1333",  "lot": 550, "exchange": "NSE_FNO"},
    {"symbol": "ICICIBANK", "security_id": "4963",  "lot": 700, "exchange": "NSE_FNO"},
    {"symbol": "SBIN",      "security_id": "3045",  "lot": 1500,"exchange": "NSE_FNO"},
    {"symbol": "BAJFINANCE","security_id": "317",   "lot": 125, "exchange": "NSE_FNO"},
    {"symbol": "AXISBANK",  "security_id": "1343",  "lot": 625, "exchange": "NSE_FNO"},
    {"symbol": "KOTAKBANK", "security_id": "1922",  "lot": 400, "exchange": "NSE_FNO"},
    {"symbol": "INDUSINDBK","security_id": "5258",  "lot": 500, "exchange": "NSE_FNO"},
    {"symbol": "BAJAJFINSV","security_id": "16675", "lot": 500, "exchange": "NSE_FNO"},
    {"symbol": "CHOLAFIN",  "security_id": "685",   "lot": 625, "exchange": "NSE_FNO"},
    {"symbol": "SRF",       "security_id": "3273",  "lot": 375, "exchange": "NSE_FNO"},
    
    # --- IT & Tech ---
    {"symbol": "WIPRO",     "security_id": "3787",  "lot": 1500,"exchange": "NSE_FNO"},
    {"symbol": "HCLTECH",   "security_id": "7229",  "lot": 700, "exchange": "NSE_FNO"},
    {"symbol": "TECHM",     "security_id": "13538", "lot": 600, "exchange": "NSE_FNO"},
    {"symbol": "LTIM",      "security_id": "17818", "lot": 150, "exchange": "NSE_FNO"},
    {"symbol": "PERSISTENT","security_id": "18365", "lot": 175, "exchange": "NSE_FNO"},
    {"symbol": "COFORGE",   "security_id": "11543", "lot": 150, "exchange": "NSE_FNO"},
    
    # --- Metals & Energy ---
    {"symbol": "TATASTEEL", "security_id": "3499",  "lot": 5500,"exchange": "NSE_FNO"},
    {"symbol": "HINDALCO",  "security_id": "1362",  "lot": 1400,"exchange": "NSE_FNO"},
    {"symbol": "JSWSTEEL",  "security_id": "11723", "lot": 675, "exchange": "NSE_FNO"},
    {"symbol": "ONGC",      "security_id": "2475",  "lot": 3850,"exchange": "NSE_FNO"},
    {"symbol": "COALINDIA", "security_id": "2031",  "lot": 2100,"exchange": "NSE_FNO"},
    {"symbol": "NTPC",      "security_id": "11630", "lot": 3000,"exchange": "NSE_FNO"},
    {"symbol": "POWERGRID", "security_id": "14977", "lot": 3600,"exchange": "NSE_FNO"},
    
    # --- Consumer & Auto ---
    {"symbol": "HINDUNILVR","security_id": "1330",  "lot": 300, "exchange": "NSE_FNO"},
    {"symbol": "ITC",       "security_id": "1660",  "lot": 1600,"exchange": "NSE_FNO"},
    {"symbol": "ASIANPAINT","security_id": "236",   "lot": 200, "exchange": "NSE_FNO"},
    {"symbol": "TITAN",     "security_id": "3506",  "lot": 175, "exchange": "NSE_FNO"},
    {"symbol": "TATAMOTORS","security_id": "3456",  "lot": 1425,"exchange": "NSE_FNO"},
    {"symbol": "M&M",       "security_id": "2031",  "lot": 350, "exchange": "NSE_FNO"},
    {"symbol": "MARUTI",    "security_id": "10999", "lot": 50,  "exchange": "NSE_FNO"},
    {"symbol": "BHARTIARTL","security_id": "10604", "lot": 950, "exchange": "NSE_FNO"},
    {"symbol": "ADANIENT",  "security_id": "25",    "lot": 300, "exchange": "NSE_FNO"},
    {"symbol": "ADANIPORTS","security_id": "15083", "lot": 800, "exchange": "NSE_FNO"},
    {"symbol": "SUNPHARMA", "security_id": "3351",  "lot": 700, "exchange": "NSE_FNO"},
    
    # --- Additional Liquid Midcaps ---
    {"symbol": "DLF",       "security_id": "14732", "lot": 1650,"exchange": "NSE_FNO"},
    {"symbol": "FEDERALBNK","security_id": "1023",  "lot": 5000,"exchange": "NSE_FNO"},
    {"symbol": "IDFCFIRSTB","security_id": "11184", "lot": 7500,"exchange": "NSE_FNO"},
    {"symbol": "GMRINFRA",  "security_id": "13528", "lot": 11250,"exchange": "NSE_FNO"},
    {"symbol": "PFC",       "security_id": "14299", "lot": 3875,"exchange": "NSE_FNO"},
    {"symbol": "RECLTD",    "security_id": "15355", "lot": 2000,"exchange": "NSE_FNO"},
    {"symbol": "TATACOMM",  "security_id": "3432",  "lot": 500, "exchange": "NSE_FNO"},
    {"symbol": "TATACONSUM","security_id": "3432",  "lot": 900, "exchange": "NSE_FNO"},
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
