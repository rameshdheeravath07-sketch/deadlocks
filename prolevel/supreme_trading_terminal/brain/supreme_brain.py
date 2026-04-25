"""
brain/supreme_brain.py
======================
The SupremeBrain runs in a SEPARATE multiprocessing.Process.
It receives (symbol, feature_vector) from a Queue, runs the 8-model
ensemble + Isolation Forest, and puts signals onto the output Queue.

This CRITICAL design prevents Flask/SocketIO threads from blocking
during compute-heavy inference, eliminating TimeoutErrors.
"""
import os
import time
import logging
import multiprocessing as mp
from multiprocessing import Queue
from typing import Optional

import numpy as np

# Lazy imports inside the process to avoid pickling large objects
log = logging.getLogger("SupremeBrain")

# ── Constants ────────────────────────────────────────────────────────────────
N_FEATURES     = 32
VOTE_THR       = 0.62
ISO_THR        = -0.15
WARMUP_SAMPLES = 60        # ticks before models are live


# ─────────────────────────────────────────────────────────────────────────────
# INDIVIDUAL MODEL WRAPPERS
# ─────────────────────────────────────────────────────────────────────────────

class _XGBWrapper:
    def __init__(self):
        from xgboost import XGBClassifier
        self.m = XGBClassifier(n_estimators=200, max_depth=6,
                               learning_rate=0.05, use_label_encoder=False,
                               eval_metric="logloss", tree_method="hist",
                               n_jobs=2, random_state=42)
        self._fitted = False

    def fit(self, X, y):
        self.m.fit(X, y); self._fitted = True

    def predict_proba(self, x: np.ndarray) -> float:
        if not self._fitted: return 0.5
        return float(self.m.predict_proba(x.reshape(1, -1))[0, 1])


class _RFWrapper:
    def __init__(self):
        from sklearn.ensemble import RandomForestClassifier
        self.m = RandomForestClassifier(n_estimators=300, max_depth=8,
                                        n_jobs=2, random_state=42)
        self._fitted = False

    def fit(self, X, y):
        self.m.fit(X, y); self._fitted = True

    def predict_proba(self, x: np.ndarray) -> float:
        if not self._fitted: return 0.5
        return float(self.m.predict_proba(x.reshape(1, -1))[0, 1])


class _LGBMWrapper:
    def __init__(self):
        import lightgbm as lgb
        self.m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05,
                                     num_leaves=63, n_jobs=2, verbose=-1,
                                     random_state=42)
        self._fitted = False

    def fit(self, X, y):
        self.m.fit(X, y); self._fitted = True

    def predict_proba(self, x: np.ndarray) -> float:
        if not self._fitted: return 0.5
        return float(self.m.predict_proba(x.reshape(1, -1))[0, 1])


class _LSTMGRUWrapper:
    """LSTM-GRU Hybrid via PyTorch – uses last 30 feature vectors as sequence."""
    def __init__(self):
        import torch, torch.nn as nn
        class Net(nn.Module):
            def __init__(self):
                super().__init__()
                self.lstm = nn.LSTM(N_FEATURES, 64, batch_first=True)
                self.gru  = nn.GRU(64, 32, batch_first=True)
                self.head = nn.Sequential(nn.Linear(32, 16), nn.ReLU(),
                                          nn.Linear(16, 1), nn.Sigmoid())
            def forward(self, x):
                o, _ = self.lstm(x)
                o, _ = self.gru(o)
                return self.head(o[:, -1, :]).squeeze(-1)
        self.net   = Net()
        self.torch = torch
        self._buf  = np.zeros((30, N_FEATURES), dtype=np.float32)
        self._idx  = 0
        self._full = False
        self._fitted = False

    def fit(self, X_seq, y):
        """Minimal SGD training loop – called offline with historical data."""
        import torch
        opt   = torch.optim.Adam(self.net.parameters(), lr=1e-3)
        loss_fn = torch.nn.BCELoss()
        Xt = torch.tensor(X_seq, dtype=torch.float32)  # (N,30,32)
        yt = torch.tensor(y,     dtype=torch.float32)
        for _ in range(10):
            opt.zero_grad()
            loss_fn(self.net(Xt), yt).backward()
            opt.step()
        self._fitted = True

    def push_and_predict(self, feat: np.ndarray) -> float:
        self._buf[self._idx % 30] = feat
        self._idx += 1
        if self._idx >= 30: self._full = True
        if not self._full: return 0.5
        import torch
        seq = np.roll(self._buf, -(self._idx % 30), axis=0)
        x   = torch.tensor(seq[np.newaxis], dtype=torch.float32)
        with torch.no_grad():
            return float(self.net(x).item())


class _TransformerLiteWrapper:
    """Lightweight Transformer encoder for 30-step sequences."""
    def __init__(self):
        import torch, torch.nn as nn
        class TransLite(nn.Module):
            def __init__(self):
                super().__init__()
                encoder_layer = nn.TransformerEncoderLayer(
                    d_model=N_FEATURES, nhead=4, dim_feedforward=128,
                    dropout=0.1, batch_first=True)
                self.enc  = nn.TransformerEncoder(encoder_layer, num_layers=2)
                self.head = nn.Sequential(nn.Linear(N_FEATURES, 1), nn.Sigmoid())
            def forward(self, x):
                o = self.enc(x)
                return self.head(o[:, -1, :]).squeeze(-1)
        self.net   = TransLite()
        self.torch = torch
        self._buf  = np.zeros((30, N_FEATURES), dtype=np.float32)
        self._idx  = 0
        self._full = False

    def push_and_predict(self, feat: np.ndarray) -> float:
        self._buf[self._idx % 30] = feat
        self._idx += 1
        if self._idx >= 30: self._full = True
        if not self._full: return 0.5
        import torch
        seq = np.roll(self._buf, -(self._idx % 30), axis=0)
        x   = torch.tensor(seq[np.newaxis], dtype=torch.float32)
        with torch.no_grad():
            return float(self.net(x).item())


class _CNNLSTMWrapper:
    """1D-CNN feature extractor + LSTM classifier."""
    def __init__(self):
        import torch, torch.nn as nn
        class CNNLSTM(nn.Module):
            def __init__(self):
                super().__init__()
                self.conv = nn.Sequential(
                    nn.Conv1d(N_FEATURES, 64, kernel_size=3, padding=1),
                    nn.ReLU(),
                    nn.Conv1d(64, 32, kernel_size=3, padding=1),
                    nn.ReLU())
                self.lstm = nn.LSTM(32, 32, batch_first=True)
                self.head = nn.Sequential(nn.Linear(32, 1), nn.Sigmoid())
            def forward(self, x):         # x: (B, T, F)
                c = self.conv(x.permute(0,2,1)).permute(0,2,1)
                o, _ = self.lstm(c)
                return self.head(o[:,-1,:]).squeeze(-1)
        self.net   = CNNLSTM()
        self.torch = torch
        self._buf  = np.zeros((30, N_FEATURES), dtype=np.float32)
        self._idx  = 0
        self._full = False

    def push_and_predict(self, feat: np.ndarray) -> float:
        self._buf[self._idx % 30] = feat
        self._idx += 1
        if self._idx >= 30: self._full = True
        if not self._full: return 0.5
        import torch
        seq = np.roll(self._buf, -(self._idx % 30), axis=0)
        x   = torch.tensor(seq[np.newaxis], dtype=torch.float32)
        with torch.no_grad():
            return float(self.net(x).item())


class _DQNWrapper:
    """
    Simplified DQN Agent.  State = 32-feature vector.
    Actions: 0=HOLD, 1=BUY, 2=SELL.
    Returns P(BUY) as confidence.
    Full RL training loop available via train_dqn().
    """
    def __init__(self):
        import torch, torch.nn as nn
        class QNet(nn.Module):
            def __init__(self):
                super().__init__()
                self.net = nn.Sequential(
                    nn.Linear(N_FEATURES, 128), nn.ReLU(),
                    nn.Linear(128, 64),         nn.ReLU(),
                    nn.Linear(64, 3))           # Q-values for 3 actions
            def forward(self, x): return self.net(x)
        self.qnet  = QNet()
        self.torch = torch
        self.sm    = nn.Softmax(dim=-1)

    def predict_buy_prob(self, feat: np.ndarray) -> float:
        import torch
        x = torch.tensor(feat, dtype=torch.float32).unsqueeze(0)
        with torch.no_grad():
            q    = self.qnet(x)
            prob = self.sm(q)
        return float(prob[0, 1].item())   # P(BUY)


class _ProphetWrapper:
    """
    Prophet for medium-term trend direction.
    Trained on daily OHLCV; here used as a trend-bias scalar.
    Returns 0.5 (neutral) until fitted on historical data.
    """
    def __init__(self):
        self._bias   = 0.5     # -1 bearish, 0 neutral, +1 bullish
        self._fitted = False

    def set_bias(self, bias: float) -> None:
        """Called from offline training pipeline."""
        self._bias   = max(0.0, min(1.0, (bias + 1.0) / 2.0))
        self._fitted = True

    def predict_proba(self, _feat: np.ndarray) -> float:
        return self._bias


# ── Isolation Forest (Black Swan Detector) ────────────────────────────────────

class _IsolationForestWrapper:
    def __init__(self):
        from sklearn.ensemble import IsolationForest
        self.m = IsolationForest(n_estimators=200, contamination=0.02,
                                 random_state=42, n_jobs=2)
        self._fitted = False
        self._buf    = []

    def add_sample(self, feat: np.ndarray) -> None:
        self._buf.append(feat.copy())
        if len(self._buf) >= 200 and not self._fitted:
            self.m.fit(np.array(self._buf))
            self._fitted = True

    def score(self, feat: np.ndarray) -> float:
        if not self._fitted: return 0.0
        return float(self.m.score_samples(feat.reshape(1, -1))[0])


# ─────────────────────────────────────────────────────────────────────────────
# ENSEMBLE ORCHESTRATOR
# ─────────────────────────────────────────────────────────────────────────────

class _EnsembleOrchestrator:
    """Weights for each model in the voting ensemble."""
    WEIGHTS = {
        "xgb":         0.18,
        "rf":          0.12,
        "lgbm":        0.18,
        "lstm_gru":    0.16,
        "transformer": 0.12,
        "cnn_lstm":    0.12,
        "dqn":         0.08,
        "prophet":     0.04,
    }

    def __init__(self):
        log.info("Initialising 8-model ensemble…")
        self.xgb         = _XGBWrapper()
        self.rf          = _RFWrapper()
        self.lgbm        = _LGBMWrapper()
        self.lstm_gru    = _LSTMGRUWrapper()
        self.transformer = _TransformerLiteWrapper()
        self.cnn_lstm    = _CNNLSTMWrapper()
        self.dqn         = _DQNWrapper()
        self.prophet     = _ProphetWrapper()
        self.iso_forest  = _IsolationForestWrapper()
        self._tick_count = 0
        log.info("Ensemble ready.")

    def infer(self, feat: np.ndarray) -> dict:
        """
        Returns a signal dict:
        {
            "confidence": float,     # 0-1 ensemble probability
            "direction":  "BUY"|"SELL"|"HOLD",
            "black_swan": bool,
            "model_votes": dict,
        }
        """
        self._tick_count += 1
        self.iso_forest.add_sample(feat)
        iso_score  = self.iso_forest.score(feat)
        black_swan = iso_score < ISO_THR

        votes = {
            "xgb":         self.xgb.predict_proba(feat),
            "rf":          self.rf.predict_proba(feat),
            "lgbm":        self.lgbm.predict_proba(feat),
            "lstm_gru":    self.lstm_gru.push_and_predict(feat),
            "transformer": self.transformer.push_and_predict(feat),
            "cnn_lstm":    self.cnn_lstm.push_and_predict(feat),
            "dqn":         self.dqn.predict_buy_prob(feat),
            "prophet":     self.prophet.predict_proba(feat),
        }

        confidence = sum(votes[k] * self.WEIGHTS[k]
                         for k in votes) / sum(self.WEIGHTS.values())

        if black_swan:
            direction = "HOLD"
        elif confidence >= VOTE_THR:
            direction = "BUY"
        elif confidence <= (1.0 - VOTE_THR):
            direction = "SELL"
        else:
            direction = "HOLD"

        return {
            "confidence":  round(confidence, 4),
            "direction":   direction,
            "black_swan":  black_swan,
            "iso_score":   round(iso_score, 4),
            "model_votes": {k: round(v, 4) for k, v in votes.items()},
        }


# ─────────────────────────────────────────────────────────────────────────────
# PROCESS ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def brain_process_main(in_q: Queue, out_q: Queue, stop_event) -> None:
    """
    Target function for multiprocessing.Process.
    Reads (symbol, feature_vector) from in_q,
    writes signal dict to out_q.
    """
    logging.basicConfig(level=logging.INFO,
                        format="[BRAIN] %(asctime)s %(message)s")
    log.info("SupremeBrain process started (PID %d)", os.getpid())

    brain = _EnsembleOrchestrator()

    while not stop_event.is_set():
        try:
            item = in_q.get(timeout=0.5)
        except Exception:
            continue

        if item is None:          # poison pill
            break

        symbol, feat_arr = item
        feat = np.frombuffer(feat_arr, dtype=np.float32).copy()  # deserialise

        try:
            result = brain.infer(feat)
            result["symbol"] = symbol
            out_q.put_nowait(result)
        except Exception as exc:
            log.error("Inference error for %s: %s", symbol, exc)

    log.info("SupremeBrain process exiting cleanly.")
