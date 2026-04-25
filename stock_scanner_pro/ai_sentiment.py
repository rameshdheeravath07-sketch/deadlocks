"""
ai_sentiment.py
───────────────
FinBERT-powered news sentiment engine.

Pipeline:
  1. Scrape top financial news headlines for an FnO symbol
  2. Run through ProsusAI/finbert (HuggingFace) for {positive, negative, neutral}
  3. Aggregate into a Market Sentiment score [-1, +1]

Caching: results are memoised for 15 minutes per symbol to avoid hammering
the inference pipeline during live scanning.
"""

from __future__ import annotations

import logging
import time
import re
from typing import Optional
from functools import lru_cache

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# ─── Lazy model loader ────────────────────────────────────────────────────────

_pipeline = None
_pipeline_lock = None


def _get_pipeline():
    """Load FinBERT pipeline lazily (first call only)."""
    global _pipeline, _pipeline_lock
    import threading
    if _pipeline_lock is None:
        _pipeline_lock = threading.Lock()
    with _pipeline_lock:
        if _pipeline is None:
            try:
                from transformers import pipeline as hf_pipeline
                logger.info("Loading FinBERT model (ProsusAI/finbert)…")
                _pipeline = hf_pipeline(
                    "text-classification",
                    model="ProsusAI/finbert",
                    tokenizer="ProsusAI/finbert",
                    top_k=None,           # return all class scores
                    truncation=True,
                    max_length=512,
                )
                logger.info("FinBERT loaded successfully.")
            except Exception as exc:
                logger.exception("Failed to load FinBERT: %s", exc)
                _pipeline = None
    return _pipeline


# ─── News scraper ─────────────────────────────────────────────────────────────

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124 Safari/537.36"
    )
}


def _fetch_moneycontrol_headlines(symbol: str, max_items: int = 10) -> list[str]:
    """Scrape Moneycontrol news headlines for a symbol."""
    url = f"https://www.moneycontrol.com/news/tags/{symbol.lower()}.html"
    headlines = []
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup.select("h2.article_title a, li.clearfix h2 a")[:max_items]:
            text = tag.get_text(strip=True)
            if len(text) > 20:
                headlines.append(text)
    except Exception as exc:
        logger.warning("Headline fetch failed for %s: %s", symbol, exc)
    return headlines


def _fetch_economic_times_headlines(symbol: str, max_items: int = 10) -> list[str]:
    """Scrape Economic Times headlines for a symbol."""
    url = f"https://economictimes.indiatimes.com/topic/{symbol.lower()}"
    headlines = []
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup.select(".eachStory h3 a, .story-box h3 a")[:max_items]:
            text = tag.get_text(strip=True)
            if len(text) > 20:
                headlines.append(text)
    except Exception as exc:
        logger.warning("ET headline fetch failed for %s: %s", symbol, exc)
    return headlines


# ─── Sentiment scorer ─────────────────────────────────────────────────────────

_CACHE: dict[str, tuple[float, float]] = {}   # symbol → (score, timestamp)
_CACHE_TTL = 900  # 15 minutes


def _aggregate_scores(results: list[list[dict]]) -> float:
    """
    Convert FinBERT outputs to a single score in [-1, +1].
    Positive → +1, Negative → -1, Neutral → 0.
    """
    total, count = 0.0, 0
    label_map = {"positive": 1.0, "negative": -1.0, "neutral": 0.0}
    for item in results:
        best = max(item, key=lambda x: x["score"])
        weight = best["score"]
        total += label_map.get(best["label"].lower(), 0.0) * weight
        count += 1
    return round(total / count, 4) if count else 0.0


def get_sentiment(symbol: str) -> dict:
    """
    Return sentiment analysis for a stock symbol.

    Returns:
        {
            "symbol": str,
            "score": float,         # -1 (bearish) to +1 (bullish)
            "label": str,           # "Bullish" | "Bearish" | "Neutral"
            "headline_count": int,
            "cached": bool,
        }
    """
    now = time.monotonic()
    if symbol in _CACHE:
        score, ts = _CACHE[symbol]
        if now - ts < _CACHE_TTL:
            label = _score_to_label(score)
            return {"symbol": symbol, "score": score, "label": label,
                    "headline_count": 0, "cached": True}

    # Gather headlines
    headlines = (
        _fetch_moneycontrol_headlines(symbol, 8)
        + _fetch_economic_times_headlines(symbol, 8)
    )
    if not headlines:
        logger.warning("No headlines found for %s — returning neutral.", symbol)
        return {"symbol": symbol, "score": 0.0, "label": "Neutral",
                "headline_count": 0, "cached": False}

    pipe = _get_pipeline()
    if pipe is None:
        logger.warning("FinBERT unavailable — returning neutral for %s.", symbol)
        return {"symbol": symbol, "score": 0.0, "label": "Neutral",
                "headline_count": len(headlines), "cached": False}

    try:
        results = pipe(headlines)
        score = _aggregate_scores(results)
    except Exception as exc:
        logger.exception("FinBERT inference error: %s", exc)
        score = 0.0

    _CACHE[symbol] = (score, now)
    return {
        "symbol": symbol,
        "score": score,
        "label": _score_to_label(score),
        "headline_count": len(headlines),
        "cached": False,
    }


def get_market_sentiment(fno_symbols: list[str]) -> dict:
    """
    Aggregate sentiment across a basket of FnO symbols.

    Returns:
        {
            "overall_score": float,     # -1 to +1
            "overall_label": str,
            "gauge_pct": int,           # 0-100 for UI gauge
            "details": list[dict],
        }
    """
    details = []
    for sym in fno_symbols[:15]:            # cap to avoid long load
        result = get_sentiment(sym)
        details.append(result)

    if not details:
        return {"overall_score": 0.0, "overall_label": "Neutral",
                "gauge_pct": 50, "details": []}

    avg = sum(d["score"] for d in details) / len(details)
    gauge_pct = int((avg + 1) / 2 * 100)   # map [-1,1] → [0,100]

    return {
        "overall_score": round(avg, 4),
        "overall_label": _score_to_label(avg),
        "gauge_pct": gauge_pct,
        "details": details,
    }


def _score_to_label(score: float) -> str:
    if score > 0.15:
        return "Bullish"
    if score < -0.15:
        return "Bearish"
    return "Neutral"
