"""
feeds/macro_engine.py
======================
Pure-NumPy macro gatekeepers.
Prices arrive from DhanFeed native instruments (MCX Crude + CDS USDINR).
No yfinance. No DataFrames.

Gates (must pass >= 2 of 3 for BULLISH signals to be allowed):
  1. Brent Crude < brent_max
  2. USD/INR     < usdinr_max
  3. Nifty 50-bar ROC >= 0
"""
import time
import warnings
import threading
import logging
from collections import deque

import numpy as np

log = logging.getLogger("MacroEngine")


class MacroEngine:
    BUF  = 200
    POLL = 30

    def __init__(self, brent_max: float = 90.0,
                 usdinr_max: float = 84.5,
                 gift_min:   float = -0.5):
        self.brent_max  = brent_max
        self.usdinr_max = usdinr_max
        self.gift_min   = gift_min
        self._bufs      = {k: deque(maxlen=self.BUF)
                           for k in ("brent", "usdinr", "nifty")}
        self.latest     = {"brent": 82.0, "usdinr": 83.5, "nifty": 22500.0}
        self.macro_ok   = True
        self.signals: dict = {}
        self._lock      = threading.RLock()
        self._running   = False

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="Macro").start()
        log.info("MacroEngine started.")

    def stop(self) -> None:
        self._running = False

    # Called by DhanFeed / RingStore monitor
    def update_brent(self, price: float) -> None:
        with self._lock:
            self.latest["brent"] = price
            self._bufs["brent"].append(price)
            self._evaluate()

    def update_usdinr(self, price: float) -> None:
        with self._lock:
            self.latest["usdinr"] = price
            self._bufs["usdinr"].append(price)
            self._evaluate()

    def update_nifty(self, price: float) -> None:
        with self._lock:
            self.latest["nifty"] = price
            self._bufs["nifty"].append(price)
            self._evaluate()

    def _loop(self) -> None:
        while self._running:
            with self._lock:
                for k in ("brent", "usdinr", "nifty"):
                    v = self.latest.get(k, 0)
                    if v:
                        self._bufs[k].append(v)
                self._evaluate()
            time.sleep(self.POLL)

    def _evaluate(self) -> None:
        brent  = self.latest.get("brent",  82.0)
        usdinr = self.latest.get("usdinr", 83.5)
        nifty  = self.latest.get("nifty",  22500.0)

        # FIX: use bool() to convert numpy.bool_ -> Python bool.
        # numpy comparisons on numpy scalars yield numpy.bool_, which is not
        # JSON-serializable and causes TypeError in SocketIO on every connect.
        brent_ok  = bool(brent  < self.brent_max)
        usdinr_ok = bool(usdinr < self.usdinr_max)

        nb    = np.array(list(self._bufs["nifty"]))
        if len(nb) >= 2:
            roc50 = float((nb[-1] - nb[-min(50, len(nb))]) /
                          (nb[-min(50, len(nb))] + 1e-8))
            # FIX: guard NaN when all nifty prices are identical (market closed)
            if np.isnan(roc50):
                roc50 = 0.0
        else:
            roc50 = 0.0
        nifty_ok = bool(roc50 >= 0)  # FIX: explicit Python bool

        bb     = np.array(list(self._bufs["brent"]))
        n_corr = min(len(bb), len(nb), 30)
        if n_corr >= 5:
            # FIX: suppress RuntimeWarning "invalid value encountered in divide"
            # that fires repeatedly when market is closed and all prices are
            # constant (std-dev == 0).  nan_to_num replaces the resulting NaN
            # correlation with 0.0 so downstream JSON serialisation never sees NaN.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                raw_corr = np.corrcoef(bb[-n_corr:], nb[-n_corr:])[0, 1]
            corr = float(np.nan_to_num(raw_corr, nan=0.0))
        else:
            corr = 0.0

        gates    = int(brent_ok) + int(usdinr_ok) + int(nifty_ok)
        macro_ok = bool(gates >= 2 and corr <= 0.65)  # FIX: explicit Python bool

        def _d(ok: bool) -> str: return "[^]" if ok else "[v]"

        self.macro_ok = macro_ok
        self.signals  = {
            # FIX: all values are now JSON-native Python types (float, bool, int, str)
            "brent":       float(brent),      "brent_ok":  brent_ok,
            "brent_dir":   _d(brent < 84),
            "usdinr":      float(usdinr),     "usdinr_ok": usdinr_ok,
            "usdinr_dir":  _d(usdinr < 84),
            "nifty":       float(nifty),      "nifty_ok":  nifty_ok,
            "nifty_dir":   _d(nifty_ok),
            "nifty_roc50": round(roc50 * 100, 3),
            "gates_passed": gates,
            "corr_risk":   round(corr, 3),
            "macro_ok":    macro_ok,
            "macro_verdict": "CLEAR" if macro_ok else "BLOCKED",
        }

    def get_signals(self) -> dict:
        with self._lock:
            return dict(self.signals) if self.signals else {
                "macro_ok": True, "macro_verdict": "LOADING"}
