"""
feeds/fno_monitor.py
=====================
Monitors every F&O stock for a sudden price move (>= RALLY_PCT %) over a
rolling RALLY_WINDOW-second window.  When triggered it fires the on_rally
callback (which emits a SocketIO popup to the browser).

Works 24/7 — simulation mode or live.  Resets the snapshot after each alert
so repeated alerts for the same move are suppressed for COOLDOWN seconds.
"""
import time
import threading
import logging
from collections import deque
from typing import Callable, Dict

log = logging.getLogger("FnOMonitor")

RALLY_PCT    = 1.5    # % move to trigger alert
SELL_PCT     = -1.5   # % drop to trigger alert
RALLY_WINDOW = 300    # 5-minute rolling window (seconds)
CHECK_EVERY  = 5      # polling interval (seconds)
COOLDOWN     = 180    # seconds before re-alerting same symbol


class FnOMonitor:
    def __init__(self, watchlist: list, ring_store,
                 on_rally: Callable, on_selloff: Callable = None):
        self._wl         = watchlist
        self._rs         = ring_store
        self._on_rally   = on_rally
        self._on_selloff = on_selloff or on_rally
        self._snaps: Dict[str, deque] = {}
        self._last_alert: Dict[str, float] = {}
        self._running    = False

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True,
                         name="FnOMonitor").start()
        log.info("FnOMonitor started (%.1f%% / %ds window).",
                 RALLY_PCT, RALLY_WINDOW)

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        while self._running:
            time.sleep(CHECK_EVERY)
            now = time.time()
            for item in self._wl:
                sym = item["symbol"]
                sid = item["security_id"]
                ring = self._rs.get_or_create(sym)
                if ring.n < 2:
                    continue
                ltp = float(ring.latest["ltp"])
                if ltp <= 0:
                    continue

                if sid not in self._snaps:
                    self._snaps[sid] = deque(maxlen=200)
                self._snaps[sid].append((now, ltp))

                # Respect cooldown
                if now - self._last_alert.get(sid, 0) < COOLDOWN:
                    continue

                # Find the oldest price within the window
                buf    = self._snaps[sid]
                cutoff = now - RALLY_WINDOW
                baseline = next(((t, p) for t, p in buf if t >= cutoff), None)
                if baseline is None:
                    continue
                old_ltp = baseline[1]
                if old_ltp <= 0:
                    continue

                pct = (ltp - old_ltp) / old_ltp * 100.0

                if pct >= RALLY_PCT or pct <= SELL_PCT:
                    direction = "UP" if pct > 0 else "DOWN"
                    alert = {
                        "symbol":     sym,
                        "ltp":        round(ltp, 2),
                        "old_ltp":    round(old_ltp, 2),
                        "pct_chg":    round(pct, 2),
                        "direction":  direction,
                        "window_min": int(RALLY_WINDOW // 60),
                        "ts":         time.strftime("%H:%M:%S"),
                    }
                    if pct > 0:
                        self._on_rally(alert)
                    else:
                        self._on_selloff(alert)
                    self._last_alert[sid] = now
                    # Reset snapshot to avoid re-firing on same candle
                    self._snaps[sid].clear()
                    self._snaps[sid].append((now, ltp))
                    log.info("FnO %s ALERT: %s %+.2f%% (%.2f -> %.2f)",
                             direction, sym, pct, old_ltp, ltp)
