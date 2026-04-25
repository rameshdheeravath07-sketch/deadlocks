"""
╔══════════════════════════════════════════════════════╗
║  NEWS ENGINE — FinBERT + RSS + Categorisation        ║
║  Geopolitical | Regulatory | Corporate               ║
╚══════════════════════════════════════════════════════╝
"""
import threading
import time
import logging
import hashlib
import re
from collections import deque
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# ── Optional imports ─────────────────────────────────────────────
try:
    import feedparser
    FEED_OK = True
except ImportError:
    FEED_OK = False

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    TRANSFORMERS_OK = True
except ImportError:
    TRANSFORMERS_OK = False
    logger.warning("Transformers not available — using lexical sentiment.")

try:
    import requests
    REQUESTS_OK = True
except ImportError:
    REQUESTS_OK = False


# ══════════════════════════════════════════════════════════════════
#  LEXICAL FALLBACK SENTIMENT
# ══════════════════════════════════════════════════════════════════

_BULL_WORDS = {
    "surge", "rally", "gain", "rise", "jump", "soar", "breakout", "outperform",
    "upgrade", "beat", "record", "bullish", "growth", "expand", "profit",
    "dividend", "buyback", "strong", "positive", "optimistic", "recovery",
}
_BEAR_WORDS = {
    "crash", "fall", "drop", "plunge", "decline", "loss", "miss", "downgrade",
    "bearish", "recession", "inflation", "rate hike", "selloff", "concern",
    "risk", "warning", "negative", "weak", "contract", "default", "crisis",
    "war", "sanction", "terror", "conflict", "geopolitical", "ban",
}

def lexical_sentiment(text: str) -> float:
    """Returns score ∈ [-1, 1]: positive = bullish."""
    words = set(re.findall(r"\b\w+\b", text.lower()))
    bull  = len(words & _BULL_WORDS)
    bear  = len(words & _BEAR_WORDS)
    total = bull + bear + 1e-6
    return (bull - bear) / total


# ══════════════════════════════════════════════════════════════════
#  FINBERT WRAPPER
# ══════════════════════════════════════════════════════════════════

class FinBERTAnalyzer:
    """
    Wraps ProsusAI/finbert for financial sentiment classification.
    Labels: positive, negative, neutral → mapped to [-1, 0, +1].
    Falls back to lexical scoring if model unavailable.
    """

    MODEL_NAME = "ProsusAI/finbert"
    _LABEL_MAP = {"positive": 1.0, "negative": -1.0, "neutral": 0.0}

    def __init__(self):
        self._pipe = None
        self._ready = False
        self._load_thread = threading.Thread(
            target=self._load, daemon=True, name="finbert-load"
        )
        self._load_thread.start()

    def _load(self):
        if not TRANSFORMERS_OK:
            logger.warning("FinBERT: transformers not available.")
            return
        try:
            logger.info("Loading FinBERT model (may take ~30s first time)…")
            self._pipe = pipeline(
                "text-classification",
                model=self.MODEL_NAME,
                tokenizer=self.MODEL_NAME,
                truncation=True,
                max_length=512,
                device=-1,  # CPU
            )
            self._ready = True
            logger.info("FinBERT loaded successfully.")
        except Exception as e:
            logger.error(f"FinBERT load failed: {e}")

    def score(self, text: str) -> float:
        """Returns sentiment score ∈ [-1, 1]."""
        if not self._ready or not text.strip():
            return lexical_sentiment(text)
        try:
            # Truncate to 512 chars to avoid OOM
            result = self._pipe(text[:512])[0]
            label  = result["label"].lower()
            conf   = float(result["score"])
            return self._LABEL_MAP.get(label, 0.0) * conf
        except Exception:
            return lexical_sentiment(text)


# ══════════════════════════════════════════════════════════════════
#  NEWS CATEGORISER
# ══════════════════════════════════════════════════════════════════

_GEO_KEYWORDS    = {"war", "conflict", "sanctions", "geopolitical", "russia",
                     "ukraine", "china", "pakistan", "terror", "missile",
                     "crude", "oil", "opec", "fed", "fomc", "powell", "rate",
                     "treasury", "bond", "dollar", "yuan", "yen"}
_REG_KEYWORDS    = {"sebi", "rbi", "regulation", "compliance", "tax",
                     "gst", "budget", "policy", "law", "penalty", "fine",
                     "ban", "circular", "nse", "bse", "exchange", "audit",
                     "insider", "fraud", "investigation"}
_CORP_KEYWORDS   = {"quarterly", "earnings", "q1", "q2", "q3", "q4",
                     "results", "revenue", "ebitda", "merger", "acquisition",
                     "ipo", "board", "dividend", "buyback", "stake",
                     "promoter", "delisting", "split"}

def categorise(text: str) -> str:
    words = set(re.findall(r"\b\w+\b", text.lower()))
    scores = {
        "Geopolitical": len(words & _GEO_KEYWORDS),
        "Regulatory":   len(words & _REG_KEYWORDS),
        "Corporate":    len(words & _CORP_KEYWORDS),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "General"


def is_market_moving(score: float, category: str) -> bool:
    """Flag articles that could move markets."""
    if abs(score) >= 0.65:
        return True
    if category == "Geopolitical" and abs(score) >= 0.40:
        return True
    if category == "Regulatory" and abs(score) >= 0.50:
        return True
    return False


# ══════════════════════════════════════════════════════════════════
#  NEWS ENGINE
# ══════════════════════════════════════════════════════════════════

class NewsEngine:
    """
    Polls RSS feeds on a background thread, scores via FinBERT,
    maintains a scrolling news deque for the UI, and exposes
    geopolitical risk score for the risk engine integration.
    """

    MAX_ITEMS       = 200   # max items in scroll buffer
    POLL_INTERVAL   = 90    # seconds between feed polls
    GEOPOLITICAL_DECAY = 0.95  # per-poll decay of geo-risk score

    def __init__(self, rss_feeds: List[str],
                 newsapi_key: str = "",
                 gnews_key: str = ""):
        self.feeds       = rss_feeds
        self.newsapi_key = newsapi_key
        self.gnews_key   = gnews_key

        self.finbert     = FinBERTAnalyzer()
        self._lock       = threading.RLock()
        self._items: deque = deque(maxlen=self.MAX_ITEMS)
        self._seen_ids: set = set()

        self.geo_risk_score: float = 0.0   # rolling geopolitical risk [-1,1]
        self._thread: Optional[threading.Thread] = None
        self._running = False

    # ──────────────────────────────────────────────────────────────
    #  Public API
    # ──────────────────────────────────────────────────────────────
    def start(self):
        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="news-poll"
        )
        self._thread.start()
        logger.info("NewsEngine started.")

    def stop(self):
        self._running = False

    def get_scroll_items(self, limit: int = 50) -> List[dict]:
        with self._lock:
            return list(self._items)[:limit]

    def get_geo_risk(self) -> float:
        return self.geo_risk_score

    # ──────────────────────────────────────────────────────────────
    #  Polling Loop
    # ──────────────────────────────────────────────────────────────
    def _poll_loop(self):
        while self._running:
            try:
                self._fetch_all_feeds()
                self.geo_risk_score *= self.GEOPOLITICAL_DECAY
            except Exception as e:
                logger.error(f"NewsEngine poll error: {e}")
            time.sleep(self.POLL_INTERVAL)

    def _fetch_all_feeds(self):
        if not FEED_OK:
            self._inject_synthetic_news()
            return

        for url in self.feeds:
            try:
                feed = feedparser.parse(url)
                for entry in (feed.entries or [])[:10]:
                    self._process_entry(entry)
            except Exception as e:
                logger.debug(f"Feed {url} error: {e}")

        if self.newsapi_key:
            self._fetch_newsapi()

    def _process_entry(self, entry):
        title   = getattr(entry, "title", "") or ""
        summary = getattr(entry, "summary", "") or ""
        text    = f"{title}. {summary}"
        uid     = hashlib.md5(title.encode()).hexdigest()

        if uid in self._seen_ids or not title.strip():
            return
        self._seen_ids.add(uid)
        if len(self._seen_ids) > 5000:
            # Prune old seen set
            self._seen_ids = set(list(self._seen_ids)[-2000:])

        score    = self.finbert.score(text)
        category = categorise(text)
        moving   = is_market_moving(score, category)
        ts       = datetime.now().strftime("%H:%M")

        item = {
            "uid":           uid,
            "title":         title[:140],
            "category":      category,
            "sentiment":     round(score, 3),
            "sentiment_label": "↑" if score > 0.1 else ("↓" if score < -0.1 else "—"),
            "market_moving": moving,
            "timestamp":     ts,
        }

        with self._lock:
            self._items.appendleft(item)

        # Update geopolitical risk
        if category == "Geopolitical":
            self.geo_risk_score = float(
                0.7 * self.geo_risk_score + 0.3 * (-score)
            )  # negative sentiment → higher geo risk

    def _fetch_newsapi(self):
        if not REQUESTS_OK:
            return
        try:
            url = ("https://newsapi.org/v2/top-headlines"
                   f"?country=in&category=business&apiKey={self.newsapi_key}"
                   "&pageSize=20")
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                for art in r.json().get("articles", []):
                    class _E:
                        title   = art.get("title", "")
                        summary = art.get("description", "")
                    self._process_entry(_E())
        except Exception as e:
            logger.debug(f"NewsAPI error: {e}")

    def _inject_synthetic_news(self):
        """Inject placeholder news when feeds unavailable."""
        import random
        headlines = [
            ("RBI holds repo rate at 6.5%; stance remains withdrawal of accommodation",
             "Regulatory", -0.1),
            ("Nifty50 scales fresh all-time high as FII buying intensifies",
             "Corporate", 0.8),
            ("India-Pakistan tensions escalate at LoC; markets on edge",
             "Geopolitical", -0.85),
            ("Q2 IT earnings beat estimates; TCS, Infosys outperform",
             "Corporate", 0.7),
            ("SEBI mandates enhanced disclosure for FPIs above 50% concentration",
             "Regulatory", -0.3),
            ("Crude oil spikes 4% as Middle-East conflict widens",
             "Geopolitical", -0.9),
            ("Reliance Industries announces ₹75,000 Cr capex for green energy",
             "Corporate", 0.6),
            ("Federal Reserve signals one more rate hike in 2024",
             "Geopolitical", -0.5),
        ]
        for title, cat, score in random.sample(headlines, min(3, len(headlines))):
            uid = hashlib.md5(title.encode()).hexdigest()
            if uid in self._seen_ids:
                continue
            self._seen_ids.add(uid)
            moving = is_market_moving(score, cat)
            item = {
                "uid": uid, "title": title, "category": cat,
                "sentiment": score,
                "sentiment_label": "↑" if score > 0.1 else ("↓" if score < -0.1 else "—"),
                "market_moving": moving,
                "timestamp": datetime.now().strftime("%H:%M"),
            }
            with self._lock:
                self._items.appendleft(item)
            if cat == "Geopolitical":
                self.geo_risk_score = 0.7 * self.geo_risk_score + 0.3 * (-score)
