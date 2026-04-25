"""
brain/supreme_brain.py
========================
SupremeBrain — separate OS process.
v3: handles __RELOAD_MODELS__ signal from MLRetrainer.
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
    HIST=2000; RETRAIN=300
    def __init__(self):
        self.m=None; self._buf=[]; self._last=0.0
    def add(self, f):
        self._buf.append(f.copy())
        if len(self._buf)>self.HIST: self._buf=self._buf[-self.HIST:]
        if time.time()-self._last>self.RETRAIN and len(self._buf)>=100: self._retrain()
    def _retrain(self):
        X=np.array(self._buf)
        self.m=IsolationForest(n_estimators=100,contamination=0.04,random_state=42,n_jobs=1)
        self.m.fit(X); self._last=time.time()
    def score(self, f):
        if self.m is None: return 0.0
        try: return float(self.m.score_samples(f.reshape(1,-1))[0])
        except: return 0.0


class _EnsembleOrchestrator:
    WEIGHTS={"xgb":0.18,"rf":0.12,"lgb":0.18,"lstm":0.16,"tft":0.12,
             "cnn":0.12,"dqn":0.08,"prophet":0.04}

    def __init__(self, workers=4):
        from brain.models import (XGBModel,RFModel,LGBModel,LSTMGRUModel,
                                   TransformerModel,CNNLSTMModel,DQNModel,ProphetModel)
        log.info("Training 8 models...")
        self.xgb=XGBModel(); self.xgb.train()
        self.rf=RFModel(); self.rf.train()
        self.lgb=LGBModel(); self.lgb.train()
        self.lstm=LSTMGRUModel(); self.lstm.train()
        self.tft=TransformerModel(); self.tft.train()
        self.cnn=CNNLSTMModel(); self.cnn.train()
        self.dqn=DQNModel(); self.dqn.train()
        self.prophet=ProphetModel()
        self.iso=_IsoWrapper()
        self._pool=ThreadPoolExecutor(max_workers=workers)
        log.info("All 8 models ready.")

    def reload_all(self):
        """Hot-reload real-data models without restarting process."""
        log.info("BrainProcess: reloading models from cache...")
        for m in [self.xgb,self.rf,self.lgb,self.lstm,self.tft,self.cnn]:
            if hasattr(m,"reload"):
                try: m.reload()
                except Exception as e: log.error("Reload error: %s",e)
        log.info("BrainProcess: model reload complete.")

    def infer(self, feat, seq, close_arr, news_tilt=0.0):
        self.iso.add(feat)
        iso_score=self.iso.score(feat)
        black_swan=iso_score<ISO_THR

        futures={
            "xgb":    self._pool.submit(self.xgb.predict,feat),
            "rf":     self._pool.submit(self.rf.predict,feat),
            "lgb":    self._pool.submit(self.lgb.predict,feat),
            "lstm":   self._pool.submit(self.lstm.predict,seq),
            "tft":    self._pool.submit(self.tft.predict,seq),
            "cnn":    self._pool.submit(self.cnn.predict,seq),
            "dqn":    self._pool.submit(self.dqn.predict,feat),
            "prophet":self._pool.submit(self.prophet.forecast_8day,close_arr),
        }
        votes={}
        for k,f in futures.items():
            try: votes[k]=round(float(f.result(timeout=3.0)),4)
            except: votes[k]=0.5

        news_adj=max(-0.2,min(0.2,news_tilt*0.1))
        w=self.WEIGHTS
        conf=sum(votes[k]*w[k] for k in w)+news_adj
        conf=max(0.0,min(1.0,conf))

        direction=("BULLISH" if conf>=VOTE_THR else
                   "BEARISH" if conf<=1-VOTE_THR else "NEUTRAL")

        return {"confidence":conf,"direction":direction,"model_votes":votes,
                "black_swan":black_swan,"iso_score":iso_score}


def brain_process_main(in_q, out_q, stop_ev, workers=4):
    logging.basicConfig(level=logging.INFO,
        format="%(asctime)s [BRAIN] %(levelname)s %(message)s")
    log2=logging.getLogger("BrainMain")
    log2.info("BrainProcess starting (PID=%d)...",os.getpid())

    orch=_EnsembleOrchestrator(workers)
    iso_map={}

    while not stop_ev.is_set():
        try:
            item=in_q.get(timeout=0.5)
        except:
            continue

        if item is None:
            break

        sym,sid,feat_b,seq_b,close_b,news_tilt=item

        # Hot-reload signal from MLRetrainer
        if sym=="__RELOAD_MODELS__":
            orch.reload_all()
            continue

        try:
            feat=np.frombuffer(feat_b,dtype=np.float32).copy()
            seq=np.frombuffer(seq_b,dtype=np.float32).reshape(30,10).copy()
            close=np.frombuffer(close_b,dtype=np.float32).copy()
        except Exception as e:
            log2.debug("Deserialise error %s: %s",sym,e)
            continue

        if sym not in iso_map:
            iso_map[sym]=_IsoWrapper()
        iso_map[sym].add(feat)

        result=orch.infer(feat,seq,close,news_tilt)
        result["symbol"]=sym; result["security_id"]=sid

        try:
            out_q.put_nowait(result)
        except:
            pass

    log2.info("BrainProcess exiting.")
