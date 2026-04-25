"""
core/ring_buffer.py
====================
Pre-allocated per-symbol ring buffer.
Zero heap allocation on write — called on every DhanHQ WebSocket tick.
No DataFrames, no Python lists, no dict copies.
"""
import threading
import numpy as np
from typing import Dict

RING_SIZE = 512

TICK_DTYPE = np.dtype([
    ("ts",  "f8"),
    ("ltp", "f4"),
    ("vol", "f4"),
    ("bid", "f4"),
    ("ask", "f4"),
    ("oi",  "f4"),
])


class RingBuffer:
    __slots__ = ("symbol", "_buf", "_idx", "_full")

    def __init__(self, symbol: str):
        self.symbol = symbol
        self._buf   = np.zeros(RING_SIZE, dtype=TICK_DTYPE)
        self._idx   = 0
        self._full  = False

    def push(self, ts: float, ltp: float, vol: float,
             bid: float, ask: float, oi: float) -> None:
        r = self._buf[self._idx]
        r["ts"] = ts; r["ltp"] = ltp; r["vol"] = vol
        r["bid"] = bid; r["ask"] = ask; r["oi"]  = oi
        self._idx = (self._idx + 1) % RING_SIZE
        if self._idx == 0:
            self._full = True

    def snapshot(self) -> np.ndarray:
        if self._full:
            return np.roll(self._buf, -self._idx)
        return self._buf[: self._idx]

    @property
    def latest(self) -> np.void:
        idx = (self._idx - 1) % RING_SIZE if (self._idx > 0 or self._full) else 0
        return self._buf[idx]

    @property
    def n(self) -> int:
        return RING_SIZE if self._full else self._idx


class RingStore:
    """Thread-safe registry of per-symbol RingBuffers."""

    def __init__(self):
        self._store: Dict[str, RingBuffer] = {}
        self._lock  = threading.Lock()

    def get_or_create(self, sym: str) -> RingBuffer:
        with self._lock:
            if sym not in self._store:
                self._store[sym] = RingBuffer(sym)
            return self._store[sym]

    def __contains__(self, sym: str) -> bool:
        return sym in self._store

    def symbols(self) -> list:
        return list(self._store.keys())


# FIX: Global singleton — imported by app.py and dhan_feed.py
# Without this, `from core.ring_buffer import ring_store` raises ImportError.
ring_store = RingStore()
