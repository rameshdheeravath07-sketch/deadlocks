"""
brain/ml_retrainer.py
======================
ML Retrainer — v3 NEW MODULE

Replaces synthetic _synth() training with real 5-year NSE history.

Pipeline (runs nightly at ML_RETRAIN_HOUR):
  1. Pull daily OHLCV from HistoricalLoader for all 20 symbols
  2. Build 32-feature vectors + 30×10 sequence tensors from historical candles
  3. Label: y=1 if next-day close > today close + 0.2% (bullish signal)
  4. Retrain XGBoost, RF, LightGBM, LSTM-GRU, Transformer, CNN-LSTM, DQN
  5. Save models to MODEL_CACHE_DIR
  6. Signal BrainProcess to hot-reload (sends reload command via queue)

Feature engineering (same 32 features as featurize() but from OHLCV bars):
  Price/trend, Volume, RSI, MACD, ATR, VWAP, OI proxies, Volatility
"""
import os
import time
import logging
import threading
import pickle
from datetime import date
from typing import Optional, List

import numpy as np

log = logging.getLogger("MLRetrainer")

try:
    import pandas as pd
    _PANDAS = True
except ImportError:
    _PANDAS = False

try:
    import xgboost as xgb
    _XGB = True
except ImportError:
    _XGB = False

try:
    from sklearn.ensemble import RandomForestClassifier
    _RF = True
except ImportError:
    _RF = False

try:
    import lightgbm as lgb
    _LGB = True
except ImportError:
    _LGB = False

try:
    import torch
    import torch.nn as nn
    _TORCH = True
except ImportError:
    _TORCH = False

_EPS = 1e-9


# ── Feature extraction from OHLCV DataFrame ───────────────────────────────────

def _ema_series(arr: np.ndarray, span: int) -> np.ndarray:
    k = 2.0 / (span + 1)
    out = np.empty_like(arr, dtype=np.float32)
    out[0] = arr[0]
    for i in range(1, len(arr)):
        out[i] = arr[i] * k + out[i - 1] * (1 - k)
    return out


def _rsi_series(close: np.ndarray, p: int = 14) -> np.ndarray:
    n = len(close)
    rsi = np.full(n, 50.0, dtype=np.float32)
    if n < p + 1:
        return rsi
    delta = np.diff(close).astype(np.float32)
    up    = np.where(delta > 0, delta, 0.0)
    dn    = np.where(delta < 0, -delta, 0.0)
    avg_up = np.mean(up[:p]); avg_dn = np.mean(dn[:p])
    for i in range(p, n - 1):
        avg_up = (avg_up * (p - 1) + up[i]) / p
        avg_dn = (avg_dn * (p - 1) + dn[i]) / p
        rsi[i + 1] = 100.0 - 100.0 / (1.0 + avg_up / (avg_dn + _EPS))
    return rsi


def _build_features_from_ohlcv(df: "pd.DataFrame") -> tuple:
    """
    Builds (X, y) arrays from a daily OHLCV DataFrame.
    X: shape (N-1, 32) float32
    y: shape (N-1,)   int   — 1 if next close > current close + 0.2%
    """
    if not _PANDAS or df is None or len(df) < 60:
        return np.empty((0, 32), dtype=np.float32), np.empty(0, dtype=int)

    o = df["open"].values.astype(np.float32)
    h = df["high"].values.astype(np.float32)
    l = df["low"].values.astype(np.float32)
    c = df["close"].values.astype(np.float32)
    v = df["volume"].values.astype(np.float32)
    n = len(c)

    ema9  = _ema_series(c, 9)
    ema21 = _ema_series(c, 21)
    ema55 = _ema_series(c, 55)
    ema12 = _ema_series(c, 12)
    ema26 = _ema_series(c, 26)
    ema9s = _ema_series(ema12 - ema26, 9)
    rsi14 = _rsi_series(c, 14)
    rsi7  = _rsi_series(c, 7)

    # Volatility
    log_ret = np.log(c[1:] / (c[:-1] + _EPS))

    # Volume metrics
    # Volume metrics (Fixed: avoid empty slice on day 0)
    vol_ma20 = np.array([v[max(0, i-20):i].mean() if i > 0 else v[0] for i in range(n)], dtype=np.float32)

    # ATR
    prev_c = np.roll(c, 1); prev_c[0] = c[0]
    tr     = np.maximum(h - l, np.maximum(abs(h - prev_c), abs(l - prev_c)))
    atr14  = _ema_series(tr, 14)

    # VWAP (rolling 20-bar) (Fixed: avoid empty slice on day 0)
    tp      = (h + l + c) / 3.0
    vwap20  = np.array([
        (tp[max(0, i-20):i] * v[max(0, i-20):i]).sum() / (v[max(0, i-20):i].sum() + _EPS) if i > 0 else tp[0]
        for i in range(n)
    ], dtype=np.float32)

    rows = []
    for i in range(55, n - 1):
        f = np.zeros(32, dtype=np.float32)
        f[0]  = c[i]
        f[1]  = ema9[i]
        f[2]  = ema21[i]
        f[3]  = ema55[i]
        f[4]  = (c[i] - ema21[i]) / (ema21[i] + _EPS)
        f[5]  = (ema9[i] - ema55[i]) / (ema55[i] + _EPS)
        f[6]  = h[i] - l[i]
        f[7]  = float(np.log(c[i] / (c[i-20] + _EPS) + _EPS))
        f[8]  = (c[i] - c[i-5:i].mean()) / (c[i-5:i].mean() + _EPS)
        f[9]  = v[i]
        f[10] = vol_ma20[i]
        f[11] = v[i] / (vol_ma20[i] + _EPS)
        f[12] = float(np.log(f[11] + _EPS))
        f[13] = v[i-5:i].sum()
        f[14] = vwap20[i]
        f[15] = rsi14[i]
        f[16] = rsi7[i]
        f[17] = ema12[i] - ema26[i]          # MACD line
        f[18] = f[17] - ema9s[i]             # MACD histogram
        f[19] = atr14[i]
        f[20] = (c[i] - vwap20[i]) / (vwap20[i] + _EPS)
        f[21] = o[i]                          # open
        f[22] = (c[i] - o[i]) / (o[i] + _EPS)  # candle body
        f[23] = (h[i] - l[i]) / (c[i] + _EPS) * 10000  # range in bps
        f[24] = 0.0  # OI not available in historical daily (placeholder)
        f[25] = 0.0
        f[26] = 0.0
        f[27] = 0.0  # macro crude (not in historical — placeholder)
        f[28] = 0.0  # macro usdinr
        rets_w = log_ret[max(0, i-30):i]
        f[29] = float(rets_w.std()) if len(rets_w) > 1 else 0.0
        f[30] = float(np.abs(rets_w).mean()) if len(rets_w) > 0 else 0.0
        hi50  = h[max(0, i-50):i+1].max(); lo50 = l[max(0, i-50):i+1].min()
        f[31] = (c[i] - lo50) / (hi50 - lo50 + _EPS)
        rows.append(f)

    X = np.array(rows, dtype=np.float32)
    y = (c[56:] > c[55:-1] * 1.002).astype(int)   # next-day +0.2% = bullish

    return X, y


def _build_seq_from_ohlcv(c: np.ndarray, v: np.ndarray,
                           steps: int = 30, width: int = 10) -> np.ndarray:
    """Build sequence tensor for LSTM/Transformer training from close+vol arrays."""
    n = len(c)
    if n < steps + 1:
        return np.zeros((0, steps, width), dtype=np.float32)

    seqs, labels = [], []
    ema9  = _ema_series(c.astype(np.float32), 9)
    ema21 = _ema_series(c.astype(np.float32), 21)
    rsi14 = _rsi_series(c.astype(np.float32), 14)
    log_ret = np.zeros(n, dtype=np.float32)
    log_ret[1:] = np.log(c[1:] / (c[:-1] + _EPS)).astype(np.float32)

    for i in range(steps, n - 1):
        seq = np.zeros((steps, width), dtype=np.float32)
        for j in range(steps):
            idx = i - steps + j
            seq[j, 0] = c[idx]
            seq[j, 1] = log_ret[idx]
            seq[j, 2] = v[idx] if idx < len(v) else 0.0
            seq[j, 3] = 0.0  # OI placeholder
            seq[j, 4] = ema9[idx]
            seq[j, 5] = ema21[idx]
            seq[j, 6] = rsi14[idx]
            seq[j, 7] = float(np.log(c[idx] / (c[max(0, idx-20)] + _EPS) + _EPS))
            seq[j, 8] = 0.0
            seq[j, 9] = 0.0
        seqs.append(seq)
        labels.append(1 if c[i + 1] > c[i] * 1.002 else 0)

    return np.array(seqs, dtype=np.float32), np.array(labels, dtype=int)


# ── Retrainer ─────────────────────────────────────────────────────────────────

class MLRetrainer:
    """
    Collects 5yr real OHLCV from HistoricalLoader and retrains all models.
    Saves pickled models to MODEL_CACHE_DIR.
    Optionally sends reload signal to BrainProcess via brain_in_q.
    """

    def __init__(self, hist_loader, watchlist: list, model_cache_dir: str,
                 brain_in_q=None, emit_fn=None):
        self.hist_loader     = hist_loader
        self.watchlist       = watchlist
        self.model_cache_dir = model_cache_dir
        self.brain_in_q      = brain_in_q
        self._emit           = emit_fn
        self._lock           = threading.Lock()
        self._last_retrain: Optional[date] = None
        self._status: dict   = {"state": "idle"}

    def run_retrain(self) -> None:
        """Full retrain pipeline. Runs in a background thread."""
        with self._lock:
            # Prevent multiple simultaneous retrain runs
            if self._status.get("state") in ["building_dataset", "training"]:
                log.warning("MLRetrainer: Retrain already in progress, skipping duplicate trigger.")
                return
            self._status["state"] = "building_dataset"

        # Throttle PyTorch to 1 thread so it doesn't crash GitHub Codespaces
        if _TORCH:
            import torch
            torch.set_num_threads(1)

        threading.Thread(target=self._retrain, daemon=True,
                         name="MLRetrain").start()

    def get_status(self) -> dict:
        with self._lock:
            return dict(self._status)

    def _set_status(self, state: str, **kw) -> None:
        with self._lock:
            self._status = {"state": state, "ts": time.strftime("%H:%M:%S"), **kw}
        if self._emit:
            self._emit("ml_retrain_status", self._status)

    def _retrain(self) -> None:
        log.info("MLRetrainer: starting retrain on real NSE data...")
        self._set_status("building_dataset")

        # ── Aggregate data from all symbols ───────────────────────────────────
        all_X, all_y = [], []
        all_seqs, all_seq_labels = [], []

        for item in self.watchlist:
            sym = item["symbol"]
            df  = self.hist_loader.get_daily(sym) if self.hist_loader else None
            if df is None or len(df) < 100:
                log.debug("Skipping %s — insufficient history (%d rows)",
                          sym, len(df) if df is not None else 0)
                continue

            X, y = _build_features_from_ohlcv(df)
            if len(X) > 0:
                all_X.append(X); all_y.append(y)
                log.debug("Features: %s → %d rows", sym, len(X))

            if _TORCH and _PANDAS:
                c = df["close"].values.astype(np.float32)
                v = df["volume"].values.astype(np.float32)
                seqs, slabels = _build_seq_from_ohlcv(c, v)
                if len(seqs) > 0:
                    all_seqs.append(seqs); all_seq_labels.append(slabels)

        if not all_X:
            log.warning("MLRetrainer: no historical data available — retrain skipped.")
            self._set_status("failed", reason="no_data")
            return

        X_all = np.concatenate(all_X, axis=0)
        y_all = np.concatenate(all_y, axis=0)
        log.info("MLRetrainer: total dataset %d rows, %d features",
                 len(X_all), X_all.shape[1])
        self._set_status("training", rows=int(len(X_all)))

        # ── Shuffle ───────────────────────────────────────────────────────────
        idx = np.random.permutation(len(X_all))
        X_all, y_all = X_all[idx], y_all[idx]

        # ── Train flat models ─────────────────────────────────────────────────
        if _XGB:
            self._train_xgb(X_all, y_all)
        if _RF:
            self._train_rf(X_all, y_all)
        if _LGB:
            self._train_lgb(X_all, y_all)

        # ── Train sequence models ─────────────────────────────────────────────
        if all_seqs and _TORCH:
            S = np.concatenate(all_seqs, axis=0)
            L = np.concatenate(all_seq_labels, axis=0)
            idx2 = np.random.permutation(len(S))
            S, L = S[idx2], L[idx2]
            self._train_lstm(S, L)
            self._train_transformer(S, L)
            self._train_cnn(S, L)

        self._last_retrain = date.today()
        self._set_status("complete", symbols=len(self.watchlist),
                         rows=int(len(X_all)))

        # ── Signal BrainProcess to reload ─────────────────────────────────────
        if self.brain_in_q:
            try:
                self.brain_in_q.put_nowait(("__RELOAD_MODELS__", "", b"", b"", b"", 0.0))
                log.info("MLRetrainer: sent __RELOAD_MODELS__ signal to BrainProcess.")
            except Exception:
                pass

        log.info("MLRetrainer: retrain complete.")

    # ── Individual model trainers ─────────────────────────────────────────────

    def _save(self, name: str, obj) -> None:
        path = os.path.join(self.model_cache_dir, f"{name}.pkl")
        with open(path, "wb") as f:
            pickle.dump(obj, f)
        log.info("MLRetrainer: saved %s (%d KB)",
                 name, os.path.getsize(path) // 1024)

    def _train_xgb(self, X, y) -> None:
        try:
            m = xgb.XGBClassifier(
                n_estimators=300, max_depth=6, learning_rate=0.03,
                subsample=0.8, colsample_bytree=0.8,
                eval_metric="logloss", n_jobs=1, random_state=42, verbosity=0)
            m.fit(X, y)
            self._save("xgb_real", m)
            log.info("XGB retrained on %d real samples.", len(X))
        except Exception as e:
            log.error("XGB retrain error: %s", e)

    def _train_rf(self, X, y) -> None:
        try:
            m = RandomForestClassifier(
                n_estimators=200, max_depth=10, min_samples_leaf=10,
                n_jobs=1, random_state=7)
            m.fit(X, y)
            self._save("rf_real", m)
            log.info("RF retrained on %d real samples.", len(X))
        except Exception as e:
            log.error("RF retrain error: %s", e)

    def _train_lgb(self, X, y) -> None:
        try:
            m = lgb.LGBMClassifier(
                n_estimators=300, num_leaves=63, learning_rate=0.03,
                subsample=0.8, colsample_bytree=0.8,
                random_state=13, verbose=-1, n_jobs=1)
            m.fit(X, y)
            self._save("lgb_real", m)
            log.info("LGB retrained on %d real samples.", len(X))
        except Exception as e:
            log.error("LGB retrain error: %s", e)

    def _train_lstm(self, seqs: np.ndarray, labels: np.ndarray) -> None:
        try:
            import torch.nn as nn
            steps, width = seqs.shape[1], seqs.shape[2]

            class _LGNet(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.lstm = nn.LSTM(width, 64, batch_first=True)
                    self.gru  = nn.GRU(64, 32, batch_first=True)
                    self.head = nn.Sequential(
                        nn.Linear(32, 16), nn.ReLU(), nn.Dropout(0.2),
                        nn.Linear(16, 1), nn.Sigmoid())
                def forward(self, x):
                    x, _ = self.lstm(x); x, _ = self.gru(x)
                    return self.head(x[:, -1, :]).squeeze(-1)

            net = _LGNet(); net.train()
            X_t = torch.tensor(seqs); y_t = torch.tensor(labels, dtype=torch.float32)
            opt = torch.optim.Adam(net.parameters(), lr=5e-4); fn = nn.BCELoss()
            bs  = 256
            for ep in range(15):
                idx = np.random.permutation(len(X_t))
                for i in range(0, len(idx), bs):
                    bi  = idx[i:i+bs]
                    opt.zero_grad()
                    fn(net(X_t[bi]), y_t[bi]).backward()
                    opt.step()
            net.eval()
            self._save("lstm_real", net.state_dict())
            log.info("LSTM retrained on %d real sequences.", len(seqs))
        except Exception as e:
            log.error("LSTM retrain error: %s", e)

    def _train_transformer(self, seqs: np.ndarray, labels: np.ndarray) -> None:
        try:
            import torch.nn as nn
            steps, width = seqs.shape[1], seqs.shape[2]

            class _TFNet(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.proj = nn.Linear(width, 32)
                    enc = nn.TransformerEncoderLayer(
                        d_model=32, nhead=4, dim_feedforward=128,
                        dropout=0.1, batch_first=True)
                    self.enc  = nn.TransformerEncoder(enc, num_layers=2)
                    self.pool = nn.AdaptiveAvgPool1d(1)
                    self.head = nn.Sequential(nn.Linear(32, 16), nn.ReLU(),
                                              nn.Linear(16, 1), nn.Sigmoid())
                def forward(self, x):
                    x = self.proj(x); x = self.enc(x)
                    x = self.pool(x.permute(0,2,1)).squeeze(-1)
                    return self.head(x).squeeze(-1)

            net = _TFNet(); net.train()
            X_t = torch.tensor(seqs); y_t = torch.tensor(labels, dtype=torch.float32)
            opt = torch.optim.Adam(net.parameters(), lr=3e-4); fn = nn.BCELoss()
            bs  = 128
            for ep in range(10):
                idx = np.random.permutation(len(X_t))
                for i in range(0, len(idx), bs):
                    bi  = idx[i:i+bs]
                    opt.zero_grad()
                    fn(net(X_t[bi]), y_t[bi]).backward()
                    opt.step()
            net.eval()
            self._save("transformer_real", net.state_dict())
            log.info("Transformer retrained on %d real sequences.", len(seqs))
        except Exception as e:
            log.error("Transformer retrain error: %s", e)

    def _train_cnn(self, seqs: np.ndarray, labels: np.ndarray) -> None:
        try:
            import torch.nn as nn
            steps, width = seqs.shape[1], seqs.shape[2]

            class _CNNet(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.conv = nn.Sequential(
                        nn.Conv1d(width, 64, 3, padding=1), nn.ReLU(),
                        nn.Conv1d(64, 32, 3, padding=1), nn.ReLU(),
                        nn.MaxPool1d(2))
                    self.lstm = nn.LSTM(32, 32, batch_first=True)
                    self.head = nn.Sequential(nn.Linear(32, 16), nn.ReLU(),
                                              nn.Linear(16, 1), nn.Sigmoid())
                def forward(self, x):
                    x = self.conv(x.permute(0,2,1)).permute(0,2,1)
                    x, _ = self.lstm(x)
                    return self.head(x[:,-1,:]).squeeze(-1)

            net = _CNNet(); net.train()
            X_t = torch.tensor(seqs); y_t = torch.tensor(labels, dtype=torch.float32)
            opt = torch.optim.Adam(net.parameters(), lr=5e-4); fn = nn.BCELoss()
            bs  = 128
            for ep in range(12):
                idx = np.random.permutation(len(X_t))
                for i in range(0, len(idx), bs):
                    bi  = idx[i:i+bs]
                    opt.zero_grad()
                    fn(net(X_t[bi]), y_t[bi]).backward()
                    opt.step()
            net.eval()
            self._save("cnn_real", net.state_dict())
            log.info("CNN-LSTM retrained on %d real sequences.", len(seqs))
        except Exception as e:
            log.error("CNN retrain error: %s", e)
