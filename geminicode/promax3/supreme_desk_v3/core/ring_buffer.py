"""core/ring_buffer.py — pre-allocated per-symbol ring buffer (unchanged from v2)."""
import threading
import numpy as np
from typing import Dict

RING_SIZE = 512

TICK_DTYPE = np.dtype([
    ("ts",  "f8"), ("ltp", "f4"), ("vol", "f4"),
    ("bid", "f4"), ("ask", "f4"), ("oi",  "f4"),
])


class RingBuffer:
    __slots__ = ("symbol", "_buf", "_idx", "_full")

    def __init__(self, symbol: str):
        self.symbol = symbol
        self._buf   = np.zeros(RING_SIZE, dtype=TICK_DTYPE)
        self._idx   = 0
        self._full  = False

    def push(self, ts, ltp, vol, bid, ask, oi):
        r = self._buf[self._idx]
        r["ts"]=ts; r["ltp"]=ltp; r["vol"]=vol
        r["bid"]=bid; r["ask"]=ask; r["oi"]=oi
        self._idx = (self._idx + 1) % RING_SIZE
        if self._idx == 0:
            self._full = True

    def snapshot(self):
        if self._full:
            return np.roll(self._buf, -self._idx)
        return self._buf[:self._idx]

    @property
    def latest(self):
        idx = (self._idx-1) % RING_SIZE if (self._idx > 0 or self._full) else 0
        return self._buf[idx]

    @property
    def n(self):
        return RING_SIZE if self._full else self._idx


class RingStore:
    def __init__(self):
        self._store: Dict[str, RingBuffer] = {}
        self._lock  = threading.Lock()

    def get_or_create(self, sym: str) -> RingBuffer:
        with self._lock:
            if sym not in self._store:
                self._store[sym] = RingBuffer(sym)
            return self._store[sym]

    def __contains__(self, sym): return sym in self._store
    def symbols(self): return list(self._store.keys())


ring_store = RingStore()
