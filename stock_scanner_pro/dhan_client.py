"""
dhan_client.py
──────────────
DhanHQ v2.0 wrapper with:
  • Leaky-Bucket rate limiter (10 req/s for REST calls)
  • MarketFeed WebSocket manager for live OHLCV ticks
"""

from __future__ import annotations

import os
import time
import threading
import logging
from collections import deque
from typing import Callable, Optional

from dotenv import load_dotenv
from dhanhq import DhanContext, dhanhq, marketfeed

load_dotenv()
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Leaky-Bucket Rate Limiter
# ─────────────────────────────────────────────────────────────────────────────

class LeakyBucket:
    """Thread-safe leaky-bucket limiter.

    Args:
        rate: max requests per second (default 10 — DhanHQ REST limit)
    """

    def __init__(self, rate: int = 10) -> None:
        self._rate = rate                       # tokens per second
        self._allowance: float = float(rate)
        self._last_check: float = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        """Block the calling thread until a token is available."""
        with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_check
            self._last_check = now
            self._allowance += elapsed * self._rate
            if self._allowance > self._rate:
                self._allowance = float(self._rate)  # cap at bucket size
            if self._allowance < 1.0:
                sleep_time = (1.0 - self._allowance) / self._rate
                time.sleep(sleep_time)
                self._allowance = 0.0
            else:
                self._allowance -= 1.0


# ─────────────────────────────────────────────────────────────────────────────
# DhanHQ Client Wrapper
# ─────────────────────────────────────────────────────────────────────────────

class DhanClient:
    """Singleton wrapper around the dhanhq SDK.

    All REST calls go through ``_call()`` which enforces the leaky-bucket.
    The WebSocket feed is managed separately in a daemon thread.
    """

    _instance: Optional["DhanClient"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "DhanClient":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialised = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialised:
            return
        self._client_id: str = os.environ["DHAN_CLIENT_ID"]
        self._access_token: str = os.environ["DHAN_ACCESS_TOKEN"]
        self._dhan = dhanhq(DhanContext(self._client_id, self._access_token))
        self._bucket = LeakyBucket(rate=10)
        self._ws_thread: Optional[threading.Thread] = None
        self._tick_callbacks: list[Callable] = []
        self._initialised = True
        logger.info("DhanClient initialised (client_id=%s…)", self._client_id[:6])

    # ── REST helpers ──────────────────────────────────────────────────────────

    def _call(self, method: Callable, *args, **kwargs):
        """Rate-limited REST call."""
        self._bucket.acquire()
        try:
            return method(*args, **kwargs)
        except Exception as exc:
            logger.exception("Dhan REST error: %s", exc)
            return None

    def get_market_quote(self, securities: dict) -> Optional[dict]:
        """Fetch LTP / OHLCV quote for given securities dict."""
        return self._call(self._dhan.get_market_quote, securities)

    def get_option_chain(self, symbol: str, expiry: str) -> Optional[dict]:
        return self._call(self._dhan.get_option_chain, symbol, expiry)

    def search_scrip(self, search_string: str) -> Optional[list]:
        return self._call(self._dhan.search_scrip, search_string)

    # ── WebSocket Feed ────────────────────────────────────────────────────────

    def register_tick_callback(self, cb: Callable) -> None:
        """Register a function to be called with every tick dict."""
        self._tick_callbacks.append(cb)

    def _on_message(self, message: dict) -> None:
        for cb in self._tick_callbacks:
            try:
                cb(message)
            except Exception as exc:
                logger.exception("Tick callback error: %s", exc)

    def start_market_feed(self, instruments: list[tuple]) -> None:
        """
        Start the DhanHQ MarketFeed WebSocket in a daemon thread.

        Args:
            instruments: list of (exchange_segment, security_id, subscription_type)
                e.g. [(marketfeed.NSE_FNO, "1333", marketfeed.Full)]
        """
        if self._ws_thread and self._ws_thread.is_alive():
            logger.warning("MarketFeed already running — skipping re-start.")
            return

        def _run():
            try:
                feed = marketfeed.DhanFeed(
                    client_id=self._client_id,
                    access_token=self._access_token,
                    instruments=instruments,
                    subscription_code=marketfeed.Full,
                    on_message=self._on_message,
                )
                feed.run_forever()
            except Exception as exc:
                logger.exception("MarketFeed thread crashed: %s", exc)

        self._ws_thread = threading.Thread(target=_run, name="dhan-ws", daemon=True)
        self._ws_thread.start()
        logger.info("MarketFeed WebSocket started for %d instruments.", len(instruments))


# Convenience singleton accessor
def get_dhan_client() -> DhanClient:
    return DhanClient()
