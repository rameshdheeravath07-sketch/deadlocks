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
