"""
brain/models.py — 8 ML model wrappers.
v3: loads real-trained models from MODEL_CACHE_DIR if available,
    falls back to synthetic training on first boot.
"""
import os
import pickle
import logging
import numpy as np

log = logging.getLogger("Models")

try: import xgboost as xgb;                              _XGB = True
except ImportError:                                      _XGB = False
try: from sklearn.ensemble import RandomForestClassifier; _RF = True
except ImportError:                                       _RF = False
try: import lightgbm as lgb;                             _LGB = True
except ImportError:                                      _LGB = False
try: import torch; import torch.nn as nn;                _TORCH = True
except ImportError:                                      _TORCH = False
try: from prophet import Prophet;                        _PROPHET = True
except ImportError:                                      _PROPHET = False

MODEL_CACHE_DIR = os.getenv("MODEL_CACHE_DIR", "./model_cache")


def _load_pkl(name: str):
    path = os.path.join(MODEL_CACHE_DIR, f"{name}.pkl")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    return None


def _synth(n, seed):
    np.random.seed(seed)
    X = np.random.randn(n, 32).astype(np.float32)
    y = ((X[:,0]*1.2+X[:,4]+X[:,7]-X[:,24]*0.3+(X[:,11]-50)/100)>0).astype(int)
    return X, y


class XGBModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not _XGB: return
        loaded = _load_pkl("xgb_real")
        if loaded is not None:
            self.m=loaded; self.ok=True
            log.info("XGB: loaded real-data model from cache.")
            return
        X,y=_synth(n,42)
        self.m=xgb.XGBClassifier(n_estimators=100,max_depth=5,learning_rate=0.04,
            subsample=0.8,colsample_bytree=0.8,eval_metric="logloss",
            n_jobs=1,random_state=42,verbosity=0)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5
    def reload(self):
        loaded=_load_pkl("xgb_real")
        if loaded: self.m=loaded; self.ok=True; log.info("XGB: hot-reloaded.")


class RFModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not _RF: return
        loaded=_load_pkl("rf_real")
        if loaded:
            self.m=loaded; self.ok=True; log.info("RF: loaded real-data model."); return
        X,y=_synth(n,7)
        self.m=RandomForestClassifier(n_estimators=100,max_depth=8,
            min_samples_leaf=10,n_jobs=1,random_state=7)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5
    def reload(self):
        loaded=_load_pkl("rf_real")
        if loaded: self.m=loaded; self.ok=True; log.info("RF: hot-reloaded.")


class LGBModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not _LGB: return
        loaded=_load_pkl("lgb_real")
        if loaded:
            self.m=loaded; self.ok=True; log.info("LGB: loaded real-data model."); return
        X,y=_synth(n,13)
        self.m=lgb.LGBMClassifier(n_estimators=100,num_leaves=31,learning_rate=0.04,
            subsample=0.8,colsample_bytree=0.8,random_state=13,verbose=-1,n_jobs=1)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5
    def reload(self):
        loaded=_load_pkl("lgb_real")
        if loaded: self.m=loaded; self.ok=True; log.info("LGB: hot-reloaded.")


if _TORCH:
    class _LGNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm=nn.LSTM(10,32,batch_first=True)
            self.gru=nn.GRU(32,16,batch_first=True)
            self.head=nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Dropout(0.2),
                                     nn.Linear(8,1),nn.Sigmoid())
        def forward(self, x):
            x,_=self.lstm(x); x,_=self.gru(x)
            return self.head(x[:,-1,:]).squeeze(-1)

class LSTMGRUModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=400):
        if not _TORCH: return
        self.m=_LGNet(); self.m.train()
        # Try loading real weights
        sd=_load_pkl("lstm_real")
        if sd:
            try: self.m.load_state_dict(sd); self.m.eval(); self.ok=True; log.info("LSTM: loaded real."); return
            except: pass
        X=torch.randn(n,30,10); y=(X[:,-1,0]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=1e-3); fn=nn.BCELoss()
        for _ in range(25): opt.zero_grad(); fn(self.m(X),y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self, seq):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5
    def reload(self):
        sd=_load_pkl("lstm_real")
        if sd and self.m:
            try: self.m.load_state_dict(sd); self.m.eval(); log.info("LSTM: hot-reloaded.")
            except: pass


if _TORCH:
    class _TFNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj=nn.Linear(10,16)
            enc=nn.TransformerEncoderLayer(d_model=16,nhead=4,dim_feedforward=64,
                dropout=0.1,batch_first=True)
            self.enc=nn.TransformerEncoder(enc,num_layers=2)
            self.pool=nn.AdaptiveAvgPool1d(1)
            self.head=nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Linear(8,1),nn.Sigmoid())
        def forward(self, x):
            x=self.proj(x); x=self.enc(x)
            x=self.pool(x.permute(0,2,1)).squeeze(-1)
            return self.head(x).squeeze(-1)

class TransformerModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=300):
        if not _TORCH: return
        self.m=_TFNet(); self.m.train()
        sd=_load_pkl("transformer_real")
        if sd:
            try: self.m.load_state_dict(sd); self.m.eval(); self.ok=True; log.info("TFT: loaded real."); return
            except: pass
        X=torch.randn(n,30,10); y=(X[:,-1,0]+X[:,-1,3]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=5e-4); fn=nn.BCELoss()
        for _ in range(20): opt.zero_grad(); fn(self.m(X),y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self, seq):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5
    def reload(self):
        sd=_load_pkl("transformer_real")
        if sd and self.m:
            try: self.m.load_state_dict(sd); self.m.eval(); log.info("TFT: hot-reloaded.")
            except: pass


if _TORCH:
    class _CNNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv=nn.Sequential(
                nn.Conv1d(10,32,3,padding=1),nn.ReLU(),
                nn.Conv1d(32,16,3,padding=1),nn.ReLU(),nn.MaxPool1d(2))
            self.lstm=nn.LSTM(16,16,batch_first=True)
            self.head=nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Linear(8,1),nn.Sigmoid())
        def forward(self, x):
            x=self.conv(x.permute(0,2,1)).permute(0,2,1)
            x,_=self.lstm(x)
            return self.head(x[:,-1,:]).squeeze(-1)

class CNNLSTMModel:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=350):
        if not _TORCH: return
        self.m=_CNNet(); self.m.train()
        sd=_load_pkl("cnn_real")
        if sd:
            try: self.m.load_state_dict(sd); self.m.eval(); self.ok=True; log.info("CNN: loaded real."); return
            except: pass
        X=torch.randn(n,30,10); y=(X[:,-1,0]+X[:,10,2]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=8e-4); fn=nn.BCELoss()
        for _ in range(22): opt.zero_grad(); fn(self.m(X),y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self, seq):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5
    def reload(self):
        sd=_load_pkl("cnn_real")
        if sd and self.m:
            try: self.m.load_state_dict(sd); self.m.eval(); log.info("CNN: hot-reloaded.")
            except: pass


if _TORCH:
    class _DQNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.net=nn.Sequential(nn.Linear(32,128),nn.ReLU(),
                nn.Linear(128,64),nn.ReLU(),nn.Linear(64,3))
        def forward(self, x): return self.net(x)

class DQNModel:
    def __init__(self): self.m=None; self.ok=False; self._sm=None
    def train(self, n=600):
        if not _TORCH: return
        self.m=_DQNet(); self._sm=nn.Softmax(dim=-1); self.m.train()
        opt=torch.optim.Adam(self.m.parameters(),lr=5e-4); fn=nn.SmoothL1Loss()
        np.random.seed(55)
        st=np.random.randn(n,32).astype(np.float32)
        labs=((st[:,0]+st[:,4])>0).astype(np.int64)
        for _ in range(30):
            idx=np.random.randint(0,n,32)
            s=torch.tensor(st[idx]); act=torch.tensor(labs[idx])
            q=self.m(s); tq=q.clone().detach()
            for i,a in enumerate(act): tq[i,a]=1.0
            opt.zero_grad(); fn(q,tq).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.03)
        try:
            with torch.no_grad():
                q=self.m(torch.tensor(f).unsqueeze(0))
                return float(self._sm(q)[0,0].item())
        except: return 0.5


class ProphetModel:
    def __init__(self): self.ok=False
    def forecast_8day(self, close_arr: np.ndarray) -> float:
        if not _PROPHET or len(close_arr) < 20: return 0.5+np.random.normal(0,0.03)
        n_days=len(close_arr)//5
        if n_days<5: return 0.5
        daily=np.array([close_arr[i*5:(i+1)*5].mean() for i in range(n_days)])
        try:
            import pandas as pd
            df=pd.DataFrame({"ds":pd.date_range("2019-01-01",periods=len(daily),freq="D"),
                             "y":daily})
            m=Prophet(changepoint_prior_scale=0.1,seasonality_mode="additive",
                      daily_seasonality=False,weekly_seasonality=True,yearly_seasonality=True)
            m.fit(df); fut=m.make_future_dataframe(periods=8); fc=m.predict(fut)
            return float(float(fc["yhat"].iloc[-1])>daily[-1])
        except Exception as e:
            log.debug("Prophet: %s",e); return 0.5+np.random.normal(0,0.03)
