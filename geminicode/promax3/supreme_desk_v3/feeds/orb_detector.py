"""
feeds/orb_detector.py
======================
Opening Range Breakout (ORB) Detector — v3 NEW MODULE

Logic:
  1. From market open (09:15) to 09:30 — capture the Opening Range:
       ORB_HIGH = highest high across all 1-min candles 09:15-09:30
       ORB_LOW  = lowest  low  across all 1-min candles 09:15-09:30

  2. After 09:30 — watch every tick:
       BREAKOUT UP   : price > ORB_HIGH AND volume > ORB_AVG_VOL * ORB_VOLUME_MULT
       BREAKOUT DOWN : price < ORB_LOW  AND volume > ORB_AVG_VOL * ORB_VOLUME_MULT

  3. Alert fires ONCE per symbol per session (reset at midnight).

Integrates with RingBuffer for zero-latency tick access.
Emits "orb_alert" via SocketIO.
"""
import threading
import logging
from datetime import datetime, time as dtime
from typing import Dict, Optional, Callable

import numpy as np

log = logging.getLogger("ORBDetector")

ORB_BUILD_START = dtime(9, 15)
ORB_BUILD_END   = dtime(9, 30)
MARKET_CLOSE    = dtime(15, 30)


class ORBState:
    """Per-symbol ORB state."""
    __slots__ = ("high", "low", "avg_vol", "built",
                 "alerted_up", "alerted_dn", "date")

    def __init__(self):
        self.high:       float = 0.0
        self.low:        float = float("inf")
        self.avg_vol:    float = 0.0
        self.built:      bool  = False
        self.alerted_up: bool  = False
        self.alerted_dn: bool  = False
        self.date        = None   # date when state was built

    def reset(self):
        self.high = 0.0; self.low = float("inf")
        self.avg_vol = 0.0; self.built = False
        self.alerted_up = False; self.alerted_dn = False
        self.date = None


class ORBDetector:
    """
    Watches RingBuffer ticks for all watchlist symbols.
    Two phases each session:
      Phase 1 (09:15-09:30): build opening range from ring buffer snapshot
      Phase 2 (09:30+):      detect breakouts on every new tick
    """

    TICK_CHECK_SEC = 5   # how often to check for new ticks

    def __init__(self, watchlist: list, ring_store,
                 volume_mult: float = 1.5,
                 emit_fn: Optional[Callable] = None):
        self.watchlist   = watchlist
        self.ring_store  = ring_store
        self.volume_mult = volume_mult
        self._emit       = emit_fn
        self._states:    Dict[str, ORBState] = {}
        self._lock       = threading.RLock()
        self._running    = False

        for item in watchlist:
            self._states[item["symbol"]] = ORBState()

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="ORBDetector").start()
        log.info("ORBDetector started (%d symbols).", len(self.watchlist))

    def stop(self) -> None:
        self._running = False

    def get_orb(self, symbol: str) -> Optional[dict]:
        """Returns current ORB state for a symbol (for dashboard display)."""
        with self._lock:
            st = self._states.get(symbol)
            if not st or not st.built:
                return None
            return {
                "orb_high":  round(st.high, 2),
                "orb_low":   round(st.low, 2),
                "avg_vol":   round(st.avg_vol, 0),
                "built":     st.built,
            }

    def get_all_orbs(self) -> dict:
        result = {}
        for sym in self._states:
            orb = self.get_orb(sym)
            if orb:
                result[sym] = orb
        return result

    # ── Main loop ─────────────────────────────────────────────────────────────

    def _loop(self) -> None:
        import time
        while self._running:
            now  = datetime.now()
            t    = now.time()
            today = now.date()

            for item in self.watchlist:
                sym = item["symbol"]
                try:
                    self._tick(sym, t, today)
                except Exception as e:
                    log.debug("ORB tick error %s: %s", sym, e)

            time.sleep(self.TICK_CHECK_SEC)

    def _tick(self, sym: str, t: dtime, today) -> None:
        with self._lock:
            st = self._states[sym]

            # Reset state each new trading day
            if st.date is not None and st.date != today:
                st.reset()

            # Outside market hours
            if t < ORB_BUILD_START or t > MARKET_CLOSE:
                return

            ring = self.ring_store.get_or_create(sym)
            if ring.n < 3:
                return

            snap = ring.snapshot()

            # Phase 1: Build opening range (09:15-09:30)
            if ORB_BUILD_START <= t <= ORB_BUILD_END:
                # Filter ticks from today's session start
                session_start_ts = datetime.now().replace(
                    hour=9, minute=15, second=0, microsecond=0).timestamp()
                mask = snap["ts"] >= session_start_ts
                if mask.sum() < 2:
                    return
                session = snap[mask]
                st.high    = float(session["ltp"].max())
                st.low     = float(session["ltp"].min())
                st.avg_vol = float(session["vol"].mean())
                st.date    = today
                return  # Don't check breakout during build phase

            # Phase 2: Breakout detection (after 09:30)
            if not st.built and t > ORB_BUILD_END:
                # Finalise ORB if not done yet
                session_start_ts = datetime.now().replace(
                    hour=9, minute=15, second=0, microsecond=0).timestamp()
                orb_end_ts = datetime.now().replace(
                    hour=9, minute=30, second=0, microsecond=0).timestamp()
                mask = (snap["ts"] >= session_start_ts) & (snap["ts"] <= orb_end_ts)
                if mask.sum() < 2:
                    return
                session  = snap[mask]
                st.high  = float(session["ltp"].max())
                st.low   = float(session["ltp"].min())
                st.avg_vol = float(session["vol"].mean())
                st.built = True
                st.date  = today
                log.info("ORB built: %s H=%.2f L=%.2f AvgVol=%.0f",
                         sym, st.high, st.low, st.avg_vol)

            if not st.built:
                return

            # Current tick
            latest = ring.latest
            price  = float(latest["ltp"])
            vol    = float(latest["vol"])
            vol_ok = vol >= st.avg_vol * self.volume_mult

            # Breakout UP
            if not st.alerted_up and price > st.high and vol_ok:
                st.alerted_up = True
                alert = self._make_alert(sym, "UP", price, vol, st)
                log.info("ORB BREAKOUT UP: %s @ %.2f (vol=%.0f)", sym, price, vol)
                if self._emit:
                    self._emit("orb_alert", alert)

            # Breakout DOWN
            elif not st.alerted_dn and price < st.low and vol_ok:
                st.alerted_dn = True
                alert = self._make_alert(sym, "DOWN", price, vol, st)
                log.info("ORB BREAKOUT DOWN: %s @ %.2f (vol=%.0f)", sym, price, vol)
                if self._emit:
                    self._emit("orb_alert", alert)

    @staticmethod
    def _make_alert(sym, direction, price, vol, st) -> dict:
        from datetime import datetime
        side   = "UP" if direction == "UP" else "DOWN"
        ref    = st.high if direction == "UP" else st.low
        breakout_pct = round((price - ref) / (ref + 1e-9) * 100, 3)
        # Target = 2x the range above/below breakout level
        orb_range = st.high - st.low
        if direction == "UP":
            target = round(price + orb_range, 2)
            sl     = round(st.high - orb_range * 0.5, 2)
        else:
            target = round(price - orb_range, 2)
            sl     = round(st.low  + orb_range * 0.5, 2)

        return {
            "symbol":       sym,
            "direction":    side,
            "price":        round(price, 2),
            "orb_high":     round(st.high, 2),
            "orb_low":      round(st.low, 2),
            "breakout_pct": breakout_pct,
            "volume":       round(vol, 0),
            "avg_vol":      round(st.avg_vol, 0),
            "vol_mult":     round(vol / (st.avg_vol + 1e-9), 2),
            "target":       target,
            "sl":           sl,
            "ts":           datetime.now().strftime("%H:%M:%S"),
        }
