"""
brain/supreme_brain.py
========================
SupremeBrain runs in a SEPARATE multiprocessing.Process.
This is the CRITICAL fix that eliminates TimeoutErrors for 200+ stocks.

IPC Protocol:
  brain_in_q  <- (symbol, sid, feat_bytes, seq_bytes, close_bytes, news_tilt)
  brain_out_q -> result dict
"""
import os
import time
import logging
import multiprocessing as mp
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

import numpy as np
from sklearn.ensemble import IsolationForest

log = logging.getLogger("SupremeBrain")

VOTE_THR = 0.60
ISO_THR  = -0.15


class _IsoWrapper:
    HIST    = 2000
    RETRAIN = 300

    def __init__(self):
        self.m: Optional[IsolationForest] = None
        self._buf  = []
        self._last = 0.0

    def add(self, f: np.ndarray):
        self._buf.append(f.copy())
        if len(self._buf) > self.HIST:
            self._buf = self._buf[-self.HIST:]
        if time.time() - self._last > self.RETRAIN and len(self._buf) >= 100:
            self._retrain()

    def _retrain(self):
        X = np.array(self._buf)
        self.m = IsolationForest(
            n_estimators=100, contamination=0.04, random_state=42, n_jobs=1)  # FIX: n_jobs=1
        self.m.fit(X)
        self._last = time.time()

    def score(self, f: np.ndarray) -> float:
        if self.m is None: return 0.0
        try: return float(self.m.score_samples(f.reshape(1, -1))[0])
        except: return 0.0


class _EnsembleOrchestrator:
    WEIGHTS = {
        "xgb": 0.18, "rf": 0.12, "lgb": 0.18,
        "lstm": 0.16, "tft": 0.12, "cnn": 0.12,
        "dqn": 0.08, "prophet": 0.04,
    }

    def __init__(self, workers: int = 4):
        from brain.models import (XGBModel, RFModel, LGBModel, LSTMGRUModel,
                                   TransformerModel, CNNLSTMModel, DQNModel, ProphetModel)
        log.info("Training 8 models...")
        self.xgb     = XGBModel();       self.xgb.train()
        self.rf      = RFModel();        self.rf.train()
        self.lgb     = LGBModel();       self.lgb.train()
        self.lstm    = LSTMGRUModel();   self.lstm.train()
        self.tft     = TransformerModel(); self.tft.train()
        self.cnn     = CNNLSTMModel();   self.cnn.train()
        self.dqn     = DQNModel();       self.dqn.train()
        self.prophet = ProphetModel()
        self.iso     = _IsoWrapper()
        self._pool   = ThreadPoolExecutor(max_workers=workers)
        log.info("All 8 models ready.")

    def infer(self, feat: np.ndarray, seq: np.ndarray,
              close_arr: np.ndarray, news_tilt: float = 0.0) -> dict:
        self.iso.add(feat)
        iso_score  = self.iso.score(feat)
        black_swan = iso_score < ISO_THR

        # Parallel inference via ThreadPoolExecutor
        futures = {
            "xgb":     self._pool.submit(self.xgb.predict,           feat),
            "rf":      self._pool.submit(self.rf.predict,            feat),
            "lgb":     self._pool.submit(self.lgb.predict,           feat),
            "lstm":    self._pool.submit(self.lstm.predict,          seq),
            "tft":     self._pool.submit(self.tft.predict,           seq),
            "cnn":     self._pool.submit(self.cnn.predict,           seq),
            "dqn":     self._pool.submit(self.dqn.predict,           feat),
            "prophet": self._pool.submit(self.prophet.forecast_8day, close_arr),
        }
        votes = {k: f.result() for k, f in futures.items()}

        w   = self.WEIGHTS
        tot = sum(w.values())
        conf = float(np.clip(
            sum(votes[k] * w[k] for k in w) / tot
            + float(np.clip(news_tilt * 0.05, -0.05, 0.05)),
            0.0, 1.0))

        direction = ("HOLD"    if black_swan else
                     "BULLISH" if conf >= VOTE_THR else
                     "BEARISH" if conf <= 1 - VOTE_THR else "NEUTRAL")
        return {
            "confidence":  round(conf, 4),
            "direction":   direction,
            "black_swan":  black_swan,
            "iso_score":   round(iso_score, 4),
            "model_votes": {k: round(v, 4) for k, v in votes.items()},
        }


def brain_process_main(in_q: mp.Queue, out_q: mp.Queue,
                       stop_evt: mp.Event, workers: int = 4):
    """Entry point for the separate OS process."""
    logging.basicConfig(level=logging.INFO,
                        format="[BRAIN %(asctime)s] %(message)s")
    log.info("BrainProcess started PID=%d", os.getpid())
    brain = _EnsembleOrchestrator(workers=workers)

    while not stop_evt.is_set():
        try:
            item = in_q.get(timeout=0.5)
        except Exception:
            continue
        if item is None:
            break

        sym, sid, feat_b, seq_b, close_b, news_tilt = item
        feat  = np.frombuffer(feat_b,  dtype=np.float32).copy()
        seq   = np.frombuffer(seq_b,   dtype=np.float32).reshape(30, 10).copy()
        close = np.frombuffer(close_b, dtype=np.float32).copy()

        try:
            res = brain.infer(feat, seq, close, news_tilt)
            res["symbol"] = sym
            res["security_id"] = sid
            out_q.put_nowait(res)
        except Exception as e:
            log.error("Infer %s: %s", sym, e)

    log.info("BrainProcess exiting.")
