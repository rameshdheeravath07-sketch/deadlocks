"""
╔══════════════════════════════════════════════════════╗
║  RISK ENGINE — Black Swan & Tail-Risk Management     ║
║  Isolation Forest + 3-Sigma Detector                 ║
╚══════════════════════════════════════════════════════╝
"""
import logging
import threading
import time
from collections import deque
from typing import Optional

import numpy as np
from sklearn.ensemble import IsolationForest

logger = logging.getLogger(__name__)


class BlackSwanEvent:
    """Immutable record of a detected Black Swan."""
    def __init__(self, symbol: str, trigger: str,
                 sigma: float, timestamp: str):
        self.symbol    = symbol
        self.trigger   = trigger   # "price_spike" | "volume_surge" | "isolation"
        self.sigma     = sigma
        self.timestamp = timestamp
        self.severity  = "CRITICAL" if sigma > 5 else "HIGH" if sigma > 4 else "ELEVATED"

    def to_dict(self) -> dict:
        return {
            "symbol":    self.symbol,
            "trigger":   self.trigger,
            "sigma":     round(self.sigma, 2),
            "timestamp": self.timestamp,
            "severity":  self.severity,
        }


class RiskEngine:
    """
    Multi-layer tail-risk filter:

    Layer 1 — Z-Score Monitor:
        Continuous 3-sigma detection on price returns and volume.
        Trained on rolling 10-year historical norm (approximated via
        exponential moving statistics).

    Layer 2 — Isolation Forest:
        Unsupervised anomaly detection on (return, volume, spread)
        feature space. contamination param set per config.

    State machine:
        NORMAL → WATCH → BLACK_SWAN → FREEZE (buy signals blocked)
    """

    STATES = ["NORMAL", "WATCH", "BLACK_SWAN", "FREEZE"]
    HISTORY_SIZE = 2000   # ~10 trading days of 1-min bars

    def __init__(self, sigma_threshold: float = 3.0,
                 contamination: float = 0.05):
        self.sigma_threshold = sigma_threshold
        self.contamination   = contamination
        self.state           = "NORMAL"
        self.freeze_buy      = False
        self.active_events: list[BlackSwanEvent] = []
        self._lock           = threading.RLock()

        # Per-symbol buffers for streaming anomaly detection
        self._price_buf:  deque = deque(maxlen=self.HISTORY_SIZE)
        self._volume_buf: deque = deque(maxlen=self.HISTORY_SIZE)
        self._spread_buf: deque = deque(maxlen=self.HISTORY_SIZE)

        # EMA-based rolling stats (Welford-style for memory efficiency)
        self._ret_ema   = 0.0
        self._ret_var   = 0.001
        self._vol_ema   = 50000.0
        self._vol_var   = 1e9
        self._alpha     = 0.002   # EMA decay (≈500-bar half-life)

        # Isolation Forest (retrained periodically)
        self._iforest: Optional[IsolationForest] = None
        self._iforest_lock = threading.Lock()
        self._last_train   = 0.0
        self._train_interval = 300   # retrain every 5 min

        # Auto-clear Black Swan after 15 min of calm
        self._bs_clear_timer: Optional[threading.Timer] = None

    # ──────────────────────────────────────────────────────────────
    #  Main Update Entry Point
    # ──────────────────────────────────────────────────────────────
    def update(self, symbol: str, ltp: float, prev_ltp: float,
               volume: int, bid: float, ask: float) -> dict:
        """
        Called on every tick. Returns risk status dict.
        """
        if prev_ltp == 0:
            return self._status()

        ret    = (ltp - prev_ltp) / prev_ltp
        spread = (ask - bid) / ltp if ltp > 0 else 0.0

        self._update_ema_stats(ret, volume)
        self._price_buf.append(ret)
        self._volume_buf.append(float(volume))
        self._spread_buf.append(spread)

        # Layer 1: Z-score
        ret_sigma = self._z_score(ret, self._ret_ema, self._ret_var)
        vol_sigma = self._z_score(float(volume), self._vol_ema, self._vol_var)

        triggered = False
        event_sigma = 0.0
        trigger_type = ""

        if ret_sigma > self.sigma_threshold:
            triggered, event_sigma, trigger_type = True, ret_sigma, "price_spike"
        elif vol_sigma > self.sigma_threshold * 1.5:
            triggered, event_sigma, trigger_type = True, vol_sigma, "volume_surge"

        # Layer 2: Isolation Forest
        if not triggered:
            triggered, event_sigma = self._iso_check(ret, float(volume), spread)
            if triggered:
                trigger_type = "isolation_anomaly"

        if triggered:
            from datetime import datetime
            ev = BlackSwanEvent(
                symbol=symbol,
                trigger=trigger_type,
                sigma=event_sigma,
                timestamp=datetime.now().strftime("%H:%M:%S"),
            )
            self._register_event(ev)

        # Periodic retrain
        if time.time() - self._last_train > self._train_interval:
            self._async_retrain()

        return self._status()

    # ──────────────────────────────────────────────────────────────
    #  Statistical Helpers
    # ──────────────────────────────────────────────────────────────
    def _z_score(self, x: float, mu: float, var: float) -> float:
        if var <= 0:
            return 0.0
        return abs(x - mu) / (var ** 0.5)

    def _update_ema_stats(self, ret: float, vol: float):
        """Welford online EMA for mean and variance."""
        a = self._alpha
        self._ret_var = (1 - a) * (self._ret_var + a * (ret - self._ret_ema) ** 2)
        self._ret_ema = (1 - a) * self._ret_ema + a * ret
        self._vol_var = (1 - a) * (self._vol_var + a * (vol - self._vol_ema) ** 2)
        self._vol_ema = (1 - a) * self._vol_ema + a * vol

    # ──────────────────────────────────────────────────────────────
    #  Isolation Forest
    # ──────────────────────────────────────────────────────────────
    def _iso_check(self, ret: float, vol: float, spread: float):
        with self._iforest_lock:
            if self._iforest is None:
                return False, 0.0
            X = np.array([[ret, vol, spread]])
            try:
                pred  = self._iforest.predict(X)[0]
                score = -self._iforest.score_samples(X)[0]  # higher = more anomalous
                if pred == -1 and score > 0.6:
                    # Map score → pseudo-sigma
                    sigma = 3.0 + (score - 0.6) * 10
                    return True, sigma
            except Exception:
                pass
        return False, 0.0

    def _async_retrain(self):
        """Non-blocking retrain of Isolation Forest."""
        self._last_train = time.time()
        def _train():
            buf_len = len(self._price_buf)
            if buf_len < 100:
                return
            rets    = list(self._price_buf)
            vols    = list(self._volume_buf)
            spreads = list(self._spread_buf)
            n = min(len(rets), len(vols), len(spreads))
            X = np.column_stack([rets[:n], vols[:n], spreads[:n]])
            try:
                iso = IsolationForest(
                    n_estimators=100,
                    contamination=self.contamination,
                    random_state=42,
                    n_jobs=-1,
                )
                iso.fit(X)
                with self._iforest_lock:
                    self._iforest = iso
                logger.debug("IsolationForest retrained on %d samples.", n)
            except Exception as e:
                logger.error(f"IsoForest retrain failed: {e}")

        t = threading.Thread(target=_train, daemon=True, name="iso-train")
        t.start()

    # ──────────────────────────────────────────────────────────────
    #  State Machine
    # ──────────────────────────────────────────────────────────────
    def _register_event(self, ev: BlackSwanEvent):
        with self._lock:
            self.active_events.append(ev)
            # Keep only last 20 events
            self.active_events = self.active_events[-20:]

            if ev.severity == "CRITICAL":
                self.state     = "FREEZE"
                self.freeze_buy = True
                logger.critical("BLACK SWAN FREEZE: %s σ=%.1f", ev.symbol, ev.sigma)
            elif ev.severity == "HIGH":
                if self.state not in ("FREEZE",):
                    self.state = "BLACK_SWAN"
                self.freeze_buy = True
            else:
                if self.state == "NORMAL":
                    self.state = "WATCH"

            # Auto-clear after 15 min
            if self._bs_clear_timer:
                self._bs_clear_timer.cancel()
            self._bs_clear_timer = threading.Timer(900, self._auto_clear)
            self._bs_clear_timer.daemon = True
            self._bs_clear_timer.start()

    def _auto_clear(self):
        with self._lock:
            self.state     = "NORMAL"
            self.freeze_buy = False
            self.active_events.clear()
            logger.info("Risk state auto-cleared to NORMAL.")

    def _status(self) -> dict:
        with self._lock:
            return {
                "state":      self.state,
                "freeze_buy": self.freeze_buy,
                "events":     [e.to_dict() for e in self.active_events[-5:]],
                "alert_level": self._alert_level(),
            }

    def _alert_level(self) -> str:
        if self.state == "FREEZE":      return "RED"
        if self.state == "BLACK_SWAN":  return "ORANGE"
        if self.state == "WATCH":       return "YELLOW"
        return "GREEN"

    def manual_clear(self):
        """Operator can manually clear the freeze."""
        self._auto_clear()
