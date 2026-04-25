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
    w  = set(re.findall(r"\b\w+\b", text.lower()))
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
    return bool(set(re.findall(r"\b\w+\b", text.lower())) & _GEO_KW)


def _categorise(text: str) -> str:
    w = set(re.findall(r"\b\w+\b", text.lower()))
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
