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
