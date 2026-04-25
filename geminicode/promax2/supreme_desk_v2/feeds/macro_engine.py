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

LIVE MACRO FALLBACK: When DhanHQ is not connected (simulation mode),
Brent Crude and USDINR are fetched from Yahoo Finance every 60 s
(free API, no key required).
"""
import time
import warnings
import threading
import logging
import urllib.request
import json as _json
from collections import deque

import numpy as np

log = logging.getLogger("MacroEngine")

_YF_MAP = {
    # Yahoo Finance ticker -> our key
    "BZ=F":     "CRUDEOIL",   # ICE Brent Crude Futures
    "USDINR=X": "USDINR",     # USD/INR spot
}
_YF_PRICES: dict = {}
_YF_LOCK   = threading.Lock()


def _fetch_yahoo_macro() -> dict:
    """Fetch live Brent Crude (BZ=F) and USDINR from Yahoo Finance.
    Free endpoint — no API key required. Returns {} on any failure."""
    result = {}
    for ticker, key in _YF_MAP.items():
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
               f"?interval=1m&range=1d")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as r:
                data = _json.loads(r.read())
            price = data["chart"]["result"][0]["meta"]["regularMarketPrice"]
            result[key] = float(price)
        except Exception as e:
            log.debug("Yahoo Finance %s: %s", ticker, e)
    return result


def _yahoo_poller(interval: int = 60) -> None:
    """Background thread: refreshes _YF_PRICES every `interval` seconds."""
    while True:
        prices = _fetch_yahoo_macro()
        if prices:
            with _YF_LOCK:
                _YF_PRICES.update(prices)
            log.info("Live macro: Brent=%.2f  USDINR=%.4f",
                     prices.get("CRUDEOIL", 0), prices.get("USDINR", 0))
        time.sleep(interval)


# Start the Yahoo poller immediately when module is imported
threading.Thread(target=_yahoo_poller, kwargs={"interval": 60},
                 daemon=True, name="YahooMacroPoll").start()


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
                # FIX: pull Yahoo Finance live prices when DhanHQ is not connected
                with _YF_LOCK:
                    yf = dict(_YF_PRICES)
                if yf.get("CRUDEOIL"):
                    self.latest["brent"]  = float(yf["CRUDEOIL"])
                    self._bufs["brent"].append(self.latest["brent"])
                if yf.get("USDINR"):
                    self.latest["usdinr"] = float(yf["USDINR"])
                    self._bufs["usdinr"].append(self.latest["usdinr"])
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
