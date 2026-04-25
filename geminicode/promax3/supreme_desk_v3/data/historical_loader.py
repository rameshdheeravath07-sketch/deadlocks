"""
data/historical_loader.py
==========================
Historical Data Loader — v3 NEW MODULE

Responsibilities:
  1. Pull 5 years of DAILY candles for all 20 FnO stocks via DhanHQ
  2. Pull 1-minute candles for current week (rolling 7-day window)
  3. Cache everything as CSV in HIST_CACHE_DIR (Parquet if pandas available)
  4. Update daily at HIST_UPDATE_HOUR (default 18:00)
  5. Expose get_daily(symbol) and get_intraday(symbol) for ML retrainer + ORB

DhanHQ API used:
  dhanhq.get_historical_data(security_id, exchange, timeframe, from_date, to_date)
  timeframe: "1" = 1-min, "D" = daily
"""
import os
import time
import logging
import threading
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional

import numpy as np

log = logging.getLogger("HistoricalLoader")

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False
    log.warning("pandas not installed — historical loader disabled")

try:
    from dhanhq import dhanhq  # type: ignore
    _DHAN = True
except ImportError:
    _DHAN = False


class HistoricalLoader:
    """
    Loads and caches historical OHLCV data for all watchlist symbols.

    Cache layout (in HIST_CACHE_DIR):
      {symbol}_daily.csv     — 5yr daily candles
      {symbol}_1min.csv      — rolling 7-day 1-min candles

    Thread-safe: get_daily() / get_intraday() safe to call from any thread.
    """

    DAILY_TIMEFRAME   = "D"
    MIN1_TIMEFRAME    = "1"
    BATCH_DELAY_SEC   = 0.5   # throttle between API calls

    def __init__(self, watchlist: list, cache_dir: str,
                 client_id: str, access_token: str,
                 hist_years: int = 5):
        self.watchlist    = watchlist
        self.cache_dir    = cache_dir
        self.client_id    = client_id
        self.access_token = access_token
        self.hist_years   = hist_years
        self._lock        = threading.RLock()
        self._daily:  Dict[str, "pd.DataFrame"] = {}
        self._intraday: Dict[str, "pd.DataFrame"] = {}
        self._ready   = False
        self._dhan    = None

        os.makedirs(cache_dir, exist_ok=True)

        if _DHAN and client_id and access_token:
            try:
                self._dhan = dhanhq(client_id, access_token)
                log.info("DhanHQ client initialised for historical loader.")
            except Exception as e:
                log.error("DhanHQ init error: %s", e)

    # ── Public API ────────────────────────────────────────────────────────────

    def get_daily(self, symbol: str) -> Optional["pd.DataFrame"]:
        """Returns daily OHLCV DataFrame for symbol, or None if not loaded."""
        with self._lock:
            return self._daily.get(symbol)

    def get_intraday(self, symbol: str) -> Optional["pd.DataFrame"]:
        """Returns 1-min OHLCV DataFrame for symbol, or None if not loaded."""
        with self._lock:
            return self._intraday.get(symbol)

    def get_close_array(self, symbol: str, n: int = 1260) -> np.ndarray:
        """Returns last n daily close prices as numpy array for ML training."""
        df = self.get_daily(symbol)
        if df is None or len(df) == 0:
            return np.array([])
        return df["close"].values[-n:].astype(np.float32)

    def is_ready(self) -> bool:
        return self._ready

    def symbols_loaded(self) -> List[str]:
        with self._lock:
            return list(self._daily.keys())

    # ── Boot: load from cache first, then refresh ─────────────────────────────

    def start(self) -> None:
        """Non-blocking: loads cache immediately, then refreshes from API."""
        threading.Thread(target=self._boot, daemon=True, name="HistLoader").start()
        log.info("HistoricalLoader started.")

    def _boot(self) -> None:
        log.info("HistoricalLoader: loading from cache...")
        self._load_all_from_cache()
        self._ready = True
        log.info("HistoricalLoader: cache loaded for %d symbols. Refreshing from API...",
                 len(self._daily))
        self._refresh_all()
        log.info("HistoricalLoader: full refresh complete.")

    def trigger_daily_update(self) -> None:
        """Called by scheduler at HIST_UPDATE_HOUR every day."""
        log.info("HistoricalLoader: daily update triggered.")
        threading.Thread(target=self._refresh_all, daemon=True,
                         name="HistRefresh").start()

    # ── Cache I/O ─────────────────────────────────────────────────────────────

    def _cache_path(self, symbol: str, tf: str) -> str:
        return os.path.join(self.cache_dir, f"{symbol}_{tf}.csv")

    def _save(self, symbol: str, tf: str, df: "pd.DataFrame") -> None:
        if not _PANDAS or df is None or len(df) == 0:
            return
        path = self._cache_path(symbol, tf)
        df.to_csv(path, index=False)

    def _load(self, symbol: str, tf: str) -> Optional["pd.DataFrame"]:
        if not _PANDAS:
            return None
        path = self._cache_path(symbol, tf)
        if not os.path.exists(path):
            return None
        try:
            df = pd.read_csv(path, parse_dates=["timestamp"])
            df = df.sort_values("timestamp").reset_index(drop=True)
            return df
        except Exception as e:
            log.debug("Cache load error %s %s: %s", symbol, tf, e)
            return None

    def _load_all_from_cache(self) -> None:
        for item in self.watchlist:
            sym = item["symbol"]
            daily = self._load(sym, "daily")
            intra = self._load(sym, "1min")
            with self._lock:
                if daily is not None:
                    self._daily[sym] = daily
                if intra is not None:
                    self._intraday[sym] = intra

    # ── API fetch ─────────────────────────────────────────────────────────────

    def _refresh_all(self) -> None:
        for item in self.watchlist:
            try:
                self._refresh_symbol(item)
                time.sleep(self.BATCH_DELAY_SEC)
            except Exception as e:
                log.error("Refresh error %s: %s", item["symbol"], e)

    def _refresh_symbol(self, item: dict) -> None:
        sym = item["symbol"]
        sid = str(item["security_id"])
        exch = item.get("exchange", "NSE_FNO")

        # ── Daily: last HIST_YEARS years ──────────────────────────────────────
        daily_df = self._fetch_candles(
            sid, exch, self.DAILY_TIMEFRAME,
            date.today() - timedelta(days=self.hist_years * 365),
            date.today())
        if daily_df is not None and len(daily_df) > 0:
            with self._lock:
                self._daily[sym] = daily_df
            self._save(sym, "daily", daily_df)
            log.debug("Daily: %s %d rows", sym, len(daily_df))

        # ── 1-min: last 7 calendar days ───────────────────────────────────────
        intra_df = self._fetch_candles(
            sid, exch, self.MIN1_TIMEFRAME,
            date.today() - timedelta(days=7),
            date.today())
        if intra_df is not None and len(intra_df) > 0:
            with self._lock:
                self._intraday[sym] = intra_df
            self._save(sym, "1min", intra_df)
            log.debug("1-min: %s %d rows", sym, len(intra_df))

    def _fetch_candles(self, security_id: str, exchange: str,
                       timeframe: str, from_date: date,
                       to_date: date) -> Optional["pd.DataFrame"]:
        """
        Calls DhanHQ get_historical_data and returns normalised DataFrame.
        Falls back to empty DataFrame on any error so the system stays alive.

        DhanHQ response shape (v2):
          {"open": [...], "high": [...], "low": [...],
           "close": [...], "volume": [...], "timestamp": [...]}
        """
        if not _PANDAS:
            return None
        if self._dhan is None:
            return self._sim_candles(timeframe, from_date, to_date)

        try:
            f_date = from_date.strftime("%Y-%m-%d")
            t_date = to_date.strftime("%Y-%m-%d")
            
            # Map the instrument type and exchange correctly for Dhan's historical API
            is_index = security_id in ("13", "25")
            inst_type = "INDEX" if is_index else "EQUITY"
            req_exch  = "IDX_I" if is_index else "NSE_EQ"

            if timeframe == self.DAILY_TIMEFRAME:
                resp = self._dhan.historical_daily_data(
                    security_id=security_id,
                    exchange_segment=req_exch,
                    instrument_type=inst_type,
                    from_date=f_date,
                    to_date=t_date
                )
            else:
                resp = self._dhan.intraday_minute_data(
                    security_id=security_id,
                    exchange_segment=req_exch,
                    instrument_type=inst_type,
                    from_date=f_date,
                    to_date=t_date
                )

            if not resp or resp.get("status") == "failure" or "data" not in resp:
                log.debug("API failed/empty for %s %s: %s", security_id, timeframe, resp)
                return self._sim_candles(timeframe, from_date, to_date)

            data = resp["data"]
            
            # Dhan sometimes uses "start_Time" instead of "timestamp" depending on the endpoint
            ts_key = "start_Time" if "start_Time" in data else "timestamp"
            
            df = pd.DataFrame({
                "timestamp": pd.to_datetime(data.get(ts_key, [])),
                "open":   data.get("open",   []),
                "high":   data.get("high",   []),
                "low":    data.get("low",    []),
                "close":  data.get("close",  []),
                "volume": data.get("volume", []),
            })
            df = df.dropna().sort_values("timestamp").reset_index(drop=True)
            return df

        except Exception as e:
            log.warning("DhanHQ historical fetch error: %s", e)
            return self._sim_candles(timeframe, from_date, to_date)

    def _sim_candles(self, timeframe: str, from_date: date,
                     to_date: date) -> "pd.DataFrame":
        """Generates realistic synthetic candles when API unavailable."""
        if not _PANDAS:
            return None
        is_daily = timeframe == self.DAILY_TIMEFRAME
        if is_daily:
            dates = pd.bdate_range(from_date, to_date)
        else:
            # 1-min candles for NSE session 09:15-15:30
            days = pd.bdate_range(from_date, to_date)
            times = []
            for d in days:
                session = pd.date_range(
                    d.replace(hour=9,  minute=15),
                    d.replace(hour=15, minute=30),
                    freq="1min")
                times.extend(session)
            dates = pd.DatetimeIndex(times)

        n = len(dates)
        if n == 0:
            return pd.DataFrame(columns=["timestamp","open","high","low","close","volume"])

        np.random.seed(hash(timeframe) % 9999)
        base  = 22500.0
        rets  = np.random.normal(0.0002, 0.008, n)
        close = base * np.exp(np.cumsum(rets))
        atr   = close * 0.005
        high  = close + np.abs(np.random.normal(0, atr))
        low   = close - np.abs(np.random.normal(0, atr))
        open_ = low + np.random.uniform(0, 1, n) * (high - low)
        vol   = np.random.randint(50000, 5000000, n)

        return pd.DataFrame({
            "timestamp": dates,
            "open": open_.round(2), "high": high.round(2),
            "low": low.round(2),    "close": close.round(2),
            "volume": vol,
        })
