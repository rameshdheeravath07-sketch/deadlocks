"""
feeds/swing_scanner.py
=======================
Swing Scanner — v3 NEW MODULE

Runs nightly (triggered by scheduler after market close).
Uses historical daily OHLCV from HistoricalLoader.

Scan criteria:
  1. Consolidation: last N bars (default 10) have ATR < 1.5× median ATR
     AND high-low range < SWING_NEAR_RESIST_PCT (2%) of price
  2. Near resistance: price within SWING_NEAR_RESIST_PCT of a swing high
     computed over last 50 bars

Output: prioritised queue of swing setups emitted as "swing_alerts"
at market open (09:16) next morning via scheduled emit.

Exposes get_swing_queue() for dashboard /api/swings endpoint.
"""
import threading
import logging
from datetime import datetime, date, time as dtime
from typing import List, Optional

import numpy as np

log = logging.getLogger("SwingScanner")


def _atr_series(high, low, close, p=14):
    n = len(close)
    if n < p + 1:
        return np.zeros(n)
    pc = np.roll(close, 1); pc[0] = close[0]
    tr = np.maximum(high - low, np.maximum(abs(high - pc), abs(low - pc)))
    atr = np.zeros(n)
    atr[p] = tr[:p].mean()
    alpha = 1.0 / p
    for i in range(p + 1, n):
        atr[i] = atr[i-1] * (1 - alpha) + tr[i] * alpha
    return atr


def _swing_highs(high, window=10) -> np.ndarray:
    """Returns array of swing high values (peaks)."""
    n = len(high)
    peaks = []
    for i in range(window, n - window):
        if high[i] == high[i-window:i+window+1].max():
            peaks.append(high[i])
    return np.array(peaks) if peaks else high[-window:]


class SwingScanner:
    """
    Analyses historical daily OHLCV to find consolidating stocks near resistance.
    Schedules morning alert emission.
    """

    def __init__(self, watchlist: list, hist_loader,
                 consolidation_bars: int = 10,
                 near_resist_pct: float = 0.02,
                 emit_fn=None):
        self.watchlist          = watchlist
        self.hist_loader        = hist_loader
        self.consolidation_bars = consolidation_bars
        self.near_resist_pct    = near_resist_pct
        self._emit              = emit_fn
        self._queue:   List[dict] = []
        self._lock     = threading.RLock()
        self._last_run: Optional[date] = None

    def run_nightly_scan(self) -> List[dict]:
        """Called by nightly scheduler. Scans all symbols, populates queue."""
        log.info("SwingScanner: nightly scan starting...")
        results = []
        for item in self.watchlist:
            try:
                setup = self._scan_symbol(item)
                if setup:
                    results.append(setup)
            except Exception as e:
                log.error("SwingScanner error %s: %s", item["symbol"], e)

        # Sort by score (highest first)
        results.sort(key=lambda x: x["score"], reverse=True)

        with self._lock:
            self._queue    = results
            self._last_run = date.today()

        log.info("SwingScanner: found %d swing setups.", len(results))
        return results

    def emit_morning_alerts(self) -> None:
        """Called at 09:16 to push queued swing alerts to the dashboard."""
        with self._lock:
            queue = list(self._queue)
        if not queue:
            log.info("SwingScanner: no swing setups to emit.")
            return
        if self._emit:
            self._emit("swing_alerts", queue)
        log.info("SwingScanner: emitted %d morning swing alerts.", len(queue))

    def get_swing_queue(self) -> List[dict]:
        with self._lock:
            return list(self._queue)

    def _scan_symbol(self, item: dict) -> Optional[dict]:
        sym = item["symbol"]
        df  = self.hist_loader.get_daily(sym) if self.hist_loader else None

        if df is None or len(df) < 50:
            return None

        # Use last 200 bars
        df   = df.tail(200).reset_index(drop=True)
        high = df["high"].values.astype(np.float64)
        low  = df["low"].values.astype(np.float64)
        close= df["close"].values.astype(np.float64)
        vol  = df["volume"].values.astype(np.float64)
        n    = len(close)

        # ── ATR and consolidation ─────────────────────────────────────────────
        atr      = _atr_series(high, low, close, 14)
        cur_atr  = atr[-1]
        med_atr  = float(np.median(atr[atr > 0][-50:])) if (atr > 0).sum() > 5 else cur_atr

        recent_high = high[-self.consolidation_bars:].max()
        recent_low  = low[-self.consolidation_bars:].min()
        recent_range_pct = (recent_high - recent_low) / (close[-1] + 1e-9)

        consolidating = (
            cur_atr < med_atr * 1.5 and
            recent_range_pct < self.near_resist_pct * 2.0
        )

        # ── Near resistance ───────────────────────────────────────────────────
        peaks = _swing_highs(high[:-self.consolidation_bars], window=5)
        if len(peaks) == 0:
            return None

        nearest_resist = float(peaks.max())
        dist_to_resist = (nearest_resist - close[-1]) / (close[-1] + 1e-9)
        near_resist    = 0 <= dist_to_resist <= self.near_resist_pct

        if not (consolidating and near_resist):
            return None

        # ── Volume analysis ───────────────────────────────────────────────────
        avg_vol     = float(vol[-20:].mean())
        recent_vol  = float(vol[-self.consolidation_bars:].mean())
        vol_dry     = recent_vol < avg_vol * 0.8  # volume drying up = consolidation

        # ── EMA trend ─────────────────────────────────────────────────────────
        def _ema(arr, s):
            k=2.0/(s+1); v=float(arr[0])
            for x in arr[1:]: v=x*k+v*(1-k)
            return v

        ema20  = _ema(close[-20:], 20)
        ema50  = _ema(close[-50:], 50)
        uptrend = close[-1] > ema20 > ema50

        # ── Score (0-100) ─────────────────────────────────────────────────────
        score = 0
        if consolidating:  score += 30
        if near_resist:    score += 25
        if vol_dry:        score += 20
        if uptrend:        score += 25
        score = min(score, 100)

        # ── Proposed levels ───────────────────────────────────────────────────
        atr_val    = cur_atr if cur_atr > 0 else close[-1] * 0.005
        entry      = round(nearest_resist * 1.001, 2)   # just above resistance
        target_low = round(entry + atr_val * 2, 2)
        target_hi  = round(entry + atr_val * 4, 2)
        stop_loss  = round(recent_low - atr_val * 0.5, 2)

        return {
            "symbol":          sym,
            "score":           score,
            "ltp":             round(float(close[-1]), 2),
            "resistance":      round(nearest_resist, 2),
            "dist_to_resist":  round(dist_to_resist * 100, 2),
            "recent_range_pct":round(recent_range_pct * 100, 2),
            "atr":             round(cur_atr, 2),
            "atr_vs_median":   round(cur_atr / (med_atr + 1e-9), 2),
            "vol_ratio":       round(recent_vol / (avg_vol + 1e-9), 2),
            "uptrend":         uptrend,
            "ema20":           round(ema20, 2),
            "ema50":           round(ema50, 2),
            "entry":           entry,
            "target_low":      target_low,
            "target_high":     target_hi,
            "stop_loss":       stop_loss,
            "scan_date":       date.today().strftime("%Y-%m-%d"),
            "tags": [
                t for t, c in [
                    ("CONSOLIDATION", consolidating),
                    ("NEAR_RESIST",   near_resist),
                    ("VOL_DRY",       vol_dry),
                    ("UPTREND",       uptrend),
                ] if c
            ],
        }
