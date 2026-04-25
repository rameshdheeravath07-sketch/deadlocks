"""
╔══════════════════════════════════════════════════════════╗
║  RISK ENGINE — Isolation Forest + 3-Sigma Black Swan     ║
╚══════════════════════════════════════════════════════════╝
"""
import threading, time, logging
from collections import deque
from datetime import datetime
from typing import Optional
import numpy as np
from sklearn.ensemble import IsolationForest

logger = logging.getLogger(__name__)


class RiskEngine:
    """
    Two-layer anomaly detection:
        Layer 1 — Z-Score: flags 3σ price-return or volume spikes.
        Layer 2 — Isolation Forest: multivariate (return, volume, spread).

    State machine: NORMAL → WATCH → BLACK_SWAN → FREEZE
    FREEZE blocks all BUY signals system-wide.
    """

    HIST = 2000   # rolling sample buffer
    RETRAIN_INTERVAL = 300  # 5 min

    def __init__(self, sigma: float = 3.0, contamination: float = 0.04):
        self.sigma         = sigma
        self.contamination = contamination
        self.state         = "NORMAL"
        self.freeze_buy    = False
        self.events: list  = []
        self._lock         = threading.RLock()

        # Rolling feature buffers
        self._ret_buf  = deque(maxlen=self.HIST)
        self._vol_buf  = deque(maxlen=self.HIST)
        self._spd_buf  = deque(maxlen=self.HIST)

        # Welford online stats
        self._ret_mu, self._ret_var = 0.0, 1e-4
        self._vol_mu, self._vol_var = 50000.0, 1e9
        self._alpha = 0.002  # EMA decay

        self._iforest: Optional[IsolationForest] = None
        self._iforest_lock = threading.Lock()
        self._last_train   = 0.0
        self._clear_timer: Optional[threading.Timer] = None

    # ── Main update ───────────────────────────────────────────────────
    def update(self, symbol: str, ltp: float, prev: float,
               vol: int, bid: float, ask: float) -> dict:
        if prev == 0: return self._status()
        ret  = (ltp - prev) / (prev + 1e-9)
        spd  = (ask - bid)  / (ltp  + 1e-9)

        self._ema_update(ret, float(vol))
        self._ret_buf.append(ret)
        self._vol_buf.append(float(vol))
        self._spd_buf.append(spd)

        # Layer 1 — Z-score
        z_ret = abs(ret - self._ret_mu) / (self._ret_var ** 0.5 + 1e-9)
        z_vol = abs(float(vol) - self._vol_mu) / (self._vol_var ** 0.5 + 1e-9)
        triggered, sigma_val, trigger = False, 0.0, ""

        if z_ret > self.sigma:
            triggered, sigma_val, trigger = True, z_ret, "price_spike"
        elif z_vol > self.sigma * 1.6:
            triggered, sigma_val, trigger = True, z_vol, "volume_surge"

        # Layer 2 — Isolation Forest
        if not triggered:
            iso_hit, iso_sigma = self._iso_check(ret, float(vol), spd)
            if iso_hit:
                triggered, sigma_val, trigger = True, iso_sigma, "isolation_anomaly"

        if triggered:
            self._register(symbol, trigger, sigma_val)

        if time.time() - self._last_train > self.RETRAIN_INTERVAL:
            self._async_retrain()

        return self._status()

    # ── EMA stats ─────────────────────────────────────────────────────
    def _ema_update(self, ret: float, vol: float):
        a = self._alpha
        self._ret_var = (1-a)*(self._ret_var + a*(ret - self._ret_mu)**2)
        self._ret_mu  = (1-a)*self._ret_mu + a*ret
        self._vol_var = (1-a)*(self._vol_var + a*(vol - self._vol_mu)**2)
        self._vol_mu  = (1-a)*self._vol_mu + a*vol

    # ── Isolation Forest check ────────────────────────────────────────
    def _iso_check(self, ret, vol, spd) -> tuple:
        with self._iforest_lock:
            if self._iforest is None: return False, 0.0
        try:
            X   = np.array([[ret, vol, spd]])
            pred = self._iforest.predict(X)[0]
            score = -self._iforest.score_samples(X)[0]
            if pred == -1 and score > 0.58:
                return True, 3.0 + (score - 0.58) * 12
        except Exception:
            pass
        return False, 0.0

    def _async_retrain(self):
        self._last_train = time.time()
        def _train():
            n = min(len(self._ret_buf), len(self._vol_buf), len(self._spd_buf))
            if n < 100: return
            X = np.column_stack([
                list(self._ret_buf)[:n],
                list(self._vol_buf)[:n],
                list(self._spd_buf)[:n],
            ])
            iso = IsolationForest(n_estimators=100,
                                   contamination=self.contamination,
                                   random_state=42, n_jobs=-1)
            iso.fit(X)
            with self._iforest_lock:
                self._iforest = iso
            logger.debug("IsoForest retrained n=%d", n)
        threading.Thread(target=_train, daemon=True).start()

    # ── State machine ─────────────────────────────────────────────────
    def _register(self, symbol, trigger, sigma_val):
        with self._lock:
            sev = "CRITICAL" if sigma_val>5 else "HIGH" if sigma_val>4 else "ELEVATED"
            ev  = {"symbol": symbol, "trigger": trigger,
                   "sigma": round(sigma_val,2), "severity": sev,
                   "ts": datetime.now().strftime("%H:%M:%S")}
            self.events = (self.events + [ev])[-20:]
            if sev == "CRITICAL":
                self.state, self.freeze_buy = "FREEZE", True
            elif sev == "HIGH":
                self.state, self.freeze_buy = "BLACK_SWAN", True
            elif self.state == "NORMAL":
                self.state = "WATCH"
            if self._clear_timer: self._clear_timer.cancel()
            self._clear_timer = threading.Timer(900, self._auto_clear)
            self._clear_timer.daemon = True
            self._clear_timer.start()

    def _auto_clear(self):
        with self._lock:
            self.state, self.freeze_buy = "NORMAL", False
            self.events.clear()

    def manual_clear(self):
        self._auto_clear()

    def _status(self) -> dict:
        with self._lock:
            al = {"FREEZE":"RED","BLACK_SWAN":"ORANGE","WATCH":"YELLOW","NORMAL":"GREEN"}
            return {"state": self.state, "freeze_buy": self.freeze_buy,
                    "alert": al.get(self.state,"GREEN"),
                    "events": list(self.events[-5:])}
