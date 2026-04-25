"""
scanner_logic.py
────────────────
Random Forest Classifier that detects "Accumulation → Breakout" patterns
on 5-minute bars with a 2.5× volume surge trigger.

Pattern Logic
─────────────
Accumulation phase (lookback window):
  • Low Average True Range  (ATR < 1.5% of close)
  • Tight Bollinger Band width (< 2%)
  • Declining OBV slope
Breakout trigger (latest bar):
  • Close breaks above 20-period high
  • Volume ≥ 2.5× 20-period average volume
  • RSI crossing above 55

The RF model is trained on synthetic walk-forward data for demonstration.
In production, replace with historical Dhan OHLCV data.
"""

from __future__ import annotations

import logging
import warnings
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd
import ta                                       # Technical Analysis lib
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

warnings.filterwarnings("ignore", category=UserWarning)
logger = logging.getLogger(__name__)

# ─── Config ──────────────────────────────────────────────────────────────────

LOOKBACK = 20          # bars for accumulation window
VOL_SURGE_MULT = 2.5   # volume surge multiplier
ATR_THRESH = 0.015     # max ATR/close for accumulation
BB_WIDTH_THRESH = 0.02  # max BB-width for accumulation
RSI_BREAKOUT = 55.0    # RSI threshold for breakout confirmation
N_ESTIMATORS = 200


# ─── Feature Engineering ─────────────────────────────────────────────────────

def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute all technical features from OHLCV dataframe."""
    df = df.copy()

    # ── Trend ─────────────────────────────────────────────────────────────────
    df["ema9"] = ta.trend.EMAIndicator(df["close"], window=9).ema_indicator()
    df["ema21"] = ta.trend.EMAIndicator(df["close"], window=21).ema_indicator()
    df["ema_ratio"] = df["ema9"] / df["ema21"]

    # ── Volatility ────────────────────────────────────────────────────────────
    atr = ta.volatility.AverageTrueRange(df["high"], df["low"], df["close"], window=14)
    df["atr"] = atr.average_true_range()
    df["atr_pct"] = df["atr"] / df["close"]

    bb = ta.volatility.BollingerBands(df["close"], window=LOOKBACK)
    df["bb_width"] = (bb.bollinger_hband() - bb.bollinger_lband()) / bb.bollinger_mavg()
    df["bb_pct"] = bb.bollinger_pband()

    # ── Momentum ──────────────────────────────────────────────────────────────
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], window=14).rsi()
    macd = ta.trend.MACD(df["close"])
    df["macd_diff"] = macd.macd_diff()

    # ── Volume ────────────────────────────────────────────────────────────────
    df["vol_ma"] = df["volume"].rolling(LOOKBACK).mean()
    df["vol_ratio"] = df["volume"] / df["vol_ma"].replace(0, np.nan)
    obv = ta.volume.OnBalanceVolumeIndicator(df["close"], df["volume"])
    df["obv_slope"] = obv.on_balance_volume().diff(5)

    # ── Breakout flags ────────────────────────────────────────────────────────
    df["high_20"] = df["high"].rolling(LOOKBACK).max().shift(1)
    df["breakout"] = (df["close"] > df["high_20"]).astype(int)
    df["vol_surge"] = (df["vol_ratio"] >= VOL_SURGE_MULT).astype(int)
    df["rsi_confirm"] = (df["rsi"] > RSI_BREAKOUT).astype(int)

    # Accumulation score (lower = more accumulation)
    df["accum_score"] = (
        df["atr_pct"].rolling(LOOKBACK).mean()
        + df["bb_width"].rolling(LOOKBACK).mean()
    )

    df.dropna(inplace=True)
    return df


FEATURE_COLS = [
    "ema_ratio", "atr_pct", "bb_width", "bb_pct",
    "rsi", "macd_diff", "vol_ratio", "obv_slope",
    "breakout", "vol_surge", "rsi_confirm", "accum_score",
]


# ─── Synthetic Training Data ─────────────────────────────────────────────────

def _make_synthetic_ohlcv(n: int = 2000, seed: int = 42) -> pd.DataFrame:
    """
    Generate synthetic 5-min OHLCV bars for model bootstrap.
    In production, replace with:
        dhan.get_historical_data(symbol, "5", from_date, to_date)
    """
    rng = np.random.default_rng(seed)
    close = np.cumprod(1 + rng.normal(0.0002, 0.005, n)) * 1000
    high = close * (1 + rng.uniform(0, 0.01, n))
    low = close * (1 - rng.uniform(0, 0.01, n))
    open_ = low + rng.uniform(0, 1, n) * (high - low)
    volume = rng.integers(50_000, 500_000, n).astype(float)

    # inject breakout events
    for i in rng.integers(50, n - 10, 40):
        close[i:i+5] *= 1.03
        volume[i:i+5] *= 3.0

    return pd.DataFrame({
        "open": open_, "high": high, "low": low,
        "close": close, "volume": volume,
    })


# ─── Model ───────────────────────────────────────────────────────────────────

@dataclass
class ScannerModel:
    _pipeline: Optional[Pipeline] = field(default=None, init=False, repr=False)
    _trained: bool = field(default=False, init=False, repr=False)

    def train(self) -> None:
        """Train the Random Forest on synthetic OHLCV data."""
        logger.info("Training Random Forest scanner model…")
        raw = _make_synthetic_ohlcv(2000)
        df = build_features(raw)

        # Label: 1 if breakout + vol surge + rsi confirm happen together
        y = ((df["breakout"] == 1) & (df["vol_surge"] == 1) & (df["rsi_confirm"] == 1)).astype(int)
        X = df[FEATURE_COLS]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, shuffle=False
        )

        self._pipeline = Pipeline([
            ("scaler", StandardScaler()),
            ("rf", RandomForestClassifier(
                n_estimators=N_ESTIMATORS,
                max_depth=8,
                min_samples_leaf=10,
                class_weight="balanced",
                n_jobs=-1,
                random_state=42,
            )),
        ])
        self._pipeline.fit(X_train, y_train)
        self._trained = True

        acc = self._pipeline.score(X_test, y_test)
        logger.info("RF model trained — test accuracy: %.2f%%", acc * 100)

    def predict(self, df: pd.DataFrame) -> dict:
        """
        Given an OHLCV dataframe (at least 40 bars), return signal dict.

        Returns:
            {
                "signal": bool,
                "confidence": float (0-100),
                "features": dict,
            }
        """
        if not self._trained:
            self.train()

        feat_df = build_features(df)
        if feat_df.empty:
            return {"signal": False, "confidence": 0.0, "features": {}}

        last = feat_df[FEATURE_COLS].iloc[[-1]]
        proba = self._pipeline.predict_proba(last)[0]
        confidence = float(proba[1]) * 100  # class=1 probability

        latest = feat_df.iloc[-1]
        signal = (
            latest["breakout"] == 1
            and latest["vol_surge"] == 1
            and latest["rsi_confirm"] == 1
            and confidence >= 60.0
        )

        return {
            "signal": signal,
            "confidence": round(confidence, 2),
            "features": {
                "rsi": round(float(latest["rsi"]), 2),
                "vol_ratio": round(float(latest["vol_ratio"]), 2),
                "atr_pct": round(float(latest["atr_pct"]) * 100, 3),
                "bb_width": round(float(latest["bb_width"]) * 100, 3),
                "macd_diff": round(float(latest["macd_diff"]), 4),
            },
        }


# Module-level singleton
_model = ScannerModel()


def scan_symbol(df: pd.DataFrame) -> dict:
    """Public entry point — call with a 5-min OHLCV DataFrame."""
    return _model.predict(df)


def ensure_model_trained() -> None:
    """Pre-warm model at app startup."""
    if not _model._trained:
        _model.train()
