"""
feeds/risk_engine.py
=====================
Two-layer risk engine:
  Layer 1 — Z-score: 3σ price-return spike or volume surge
  Layer 2 — Isolation Forest: multivariate anomaly
State machine: NORMAL -> WATCH -> BLACK_SWAN -> FREEZE
FREEZE blocks all BULLISH signals system-wide.
"""
import time
import threading
import logging
from collections import deque
from datetime import datetime
from typing import Optional

import numpy as np
from sklearn.ensemble import IsolationForest

log = logging.getLogger("RiskEngine")


class RiskEngine:
    HIST    = 2000
    RETRAIN = 300

    def __init__(self, sigma: float = 3.0, contamination: float = 0.04):
        self.sigma         = sigma
        self.contamination = contamination
        self.state         = "NORMAL"
        self.freeze_buy    = False
        self.events: list  = []
        self._ret_buf      = deque(maxlen=self.HIST)
        self._vol_buf      = deque(maxlen=self.HIST)
        self._spd_buf      = deque(maxlen=self.HIST)
        self._ret_mu,  self._ret_var  = 0.0, 1e-4
        self._vol_mu,  self._vol_var  = 50_000.0, 1e9
        self._alpha        = 0.002
        self._iso: Optional[IsolationForest] = None
        self._iso_lock     = threading.Lock()
        self._last_train   = 0.0
        self._lock         = threading.RLock()
        self._clear_timer: Optional[threading.Timer] = None

    def update(self, symbol: str, ltp: float, prev: float,
               vol: int, bid: float, ask: float) -> dict:
        if prev == 0:
            return self._status()
        ret = (ltp - prev) / (prev + 1e-9)
        spd = (ask - bid)  / (ltp  + 1e-9)
        a   = self._alpha
        self._ret_var = (1-a)*(self._ret_var+a*(ret-self._ret_mu)**2)
        self._ret_mu  = (1-a)*self._ret_mu + a*ret
        self._vol_var = (1-a)*(self._vol_var+a*(float(vol)-self._vol_mu)**2)
        self._vol_mu  = (1-a)*self._vol_mu + a*float(vol)
        self._ret_buf.append(ret)
        self._vol_buf.append(float(vol))
        self._spd_buf.append(spd)

        z_ret = abs(ret - self._ret_mu) / (self._ret_var ** 0.5 + 1e-9)
        z_vol = abs(float(vol) - self._vol_mu) / (self._vol_var ** 0.5 + 1e-9)
        triggered, sigma_val, trigger = False, 0.0, ""

        if z_ret > self.sigma:
            triggered, sigma_val, trigger = True, z_ret, "price_spike"
        elif z_vol > self.sigma * 1.6:
            triggered, sigma_val, trigger = True, z_vol, "volume_surge"

        if not triggered:
            ih, isi = self._iso_check(ret, float(vol), spd)
            if ih:
                triggered, sigma_val, trigger = True, isi, "isolation_anomaly"

        if triggered:
            self._register(symbol, trigger, sigma_val)

        if time.time() - self._last_train > self.RETRAIN:
            self._async_retrain()

        return self._status()

    def _iso_check(self, ret: float, vol: float, spd: float) -> tuple:
        with self._iso_lock:
            if self._iso is None:
                return False, 0.0
        try:
            X    = np.array([[ret, vol, spd]])
            pred = self._iso.predict(X)[0]
            sc   = -self._iso.score_samples(X)[0]
            if pred == -1 and sc > 0.58:
                return True, 3.0 + (sc - 0.58) * 12
        except Exception:
            pass
        return False, 0.0

    def _async_retrain(self) -> None:
        self._last_train = time.time()
        def _t():
            n = min(len(self._ret_buf), len(self._vol_buf), len(self._spd_buf))
            if n < 100:
                return
            X = np.column_stack([
                list(self._ret_buf)[:n],
                list(self._vol_buf)[:n],
                list(self._spd_buf)[:n],
            ])
            iso = IsolationForest(
                n_estimators=100, contamination=self.contamination,
                random_state=42, n_jobs=1)  # FIX: n_jobs=1 — loky cannot spawn inside a spawned Process
            iso.fit(X)
            with self._iso_lock:
                self._iso = iso
        threading.Thread(target=_t, daemon=True).start()

    def _register(self, symbol: str, trigger: str, sv: float) -> None:
        with self._lock:
            sev = ("CRITICAL" if sv > 5 else "HIGH" if sv > 4 else "ELEVATED")
            ev  = {
                "symbol": symbol, "trigger": trigger,
                "sigma": round(sv, 2), "severity": sev,
                "ts": datetime.now().strftime("%H:%M:%S"),
            }
            self.events = (self.events + [ev])[-20:]
            if sev == "CRITICAL":
                self.state, self.freeze_buy = "FREEZE", True
            elif sev == "HIGH":
                self.state, self.freeze_buy = "BLACK_SWAN", True
            elif self.state == "NORMAL":
                self.state = "WATCH"
            if self._clear_timer:
                self._clear_timer.cancel()
            self._clear_timer = threading.Timer(900, self._auto_clear)
            self._clear_timer.daemon = True
            self._clear_timer.start()

    def _auto_clear(self) -> None:
        with self._lock:
            self.state, self.freeze_buy = "NORMAL", False
            self.events.clear()

    def manual_clear(self) -> None:
        self._auto_clear()

    def _status(self) -> dict:
        with self._lock:
            al = {"FREEZE": "RED", "BLACK_SWAN": "ORANGE",
                  "WATCH": "YELLOW", "NORMAL": "GREEN"}
            return {
                "state":      self.state,
                "freeze_buy": self.freeze_buy,
                "alert":      al.get(self.state, "GREEN"),
                "events":     list(self.events[-5:]),
            }
