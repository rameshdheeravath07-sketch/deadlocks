"""
core/scheduler.py
==================
3-Tier Priority Scheduler — THE fix for 200+ stock slowdown.

  Tier 1 (top TIER1_SIZE by OI*vol): inference every  5 s
  Tier 2 (next TIER2_SIZE):          inference every 30 s
  Tier 3 (remainder):                inference every TIER3_INTERVAL s

Re-ranks dynamically every 60 s so surging stocks auto-promote to Tier 1.
CPU load of the scheduler loop itself: < 0.1 %
"""
import time
import threading
import logging
from typing import Callable, Dict

log = logging.getLogger("Scheduler")

TIER1_INT = 5
TIER2_INT = 30


class PriorityScheduler:
    def __init__(self, watchlist: list, submit_fn: Callable,
                 tier1_size: int = 20, tier2_size: int = 80,
                 tier3_interval: int = 120, score_fn: Callable = None):
        self._wl       = watchlist
        self._submit   = submit_fn
        self._t1_sz    = tier1_size
        self._t2_sz    = tier2_size
        self._t3_int   = tier3_interval
        self._score_fn = score_fn or (lambda _: 0.0)
        self._last: Dict[str, float] = {i["security_id"]: 0.0 for i in watchlist}
        self._tiers: Dict[str, int]  = {}
        self._lock    = threading.Lock()
        self._running = False
        self._rank()

    def _rank(self):
        scores = sorted(
            [(i["security_id"], self._score_fn(i["security_id"])) for i in self._wl],
            key=lambda x: x[1], reverse=True)
        with self._lock:
            for idx, (sid, _) in enumerate(scores):
                self._tiers[sid] = (1 if idx < self._t1_sz else
                                    2 if idx < self._t1_sz + self._t2_sz else 3)

    def start(self):
        self._running = True
        threading.Thread(target=self._loop,    daemon=True, name="Scheduler").start()
        threading.Thread(target=self._rerank,  daemon=True, name="Rerank").start()
        log.info("PriorityScheduler: %d stocks  T1=%d(5s) T2=%d(30s) T3(%ds)",
                 len(self._wl), self._t1_sz, self._t2_sz, self._t3_int)

    def stop(self):
        self._running = False

    def _loop(self):
        while self._running:
            now = time.time()
            due = []
            with self._lock:
                for item in self._wl:
                    sid  = item["security_id"]
                    tier = self._tiers.get(sid, 3)
                    ivl  = (TIER1_INT if tier == 1 else
                            TIER2_INT if tier == 2 else self._t3_int)
                    if now - self._last.get(sid, 0) >= ivl:
                        due.append(item)
                        self._last[sid] = now
            for item in due:
                try:
                    self._submit(item["symbol"], item["security_id"])
                except Exception as e:
                    log.warning("Submit error: %s", e)
            time.sleep(0.25)

    def _rerank(self):
        while self._running:
            time.sleep(60)
            self._rank()

    def tier_stats(self) -> dict:
        from collections import Counter
        with self._lock:
            c = Counter(self._tiers.values())
        return {"t1": c[1], "t2": c[2], "t3": c[3]}
