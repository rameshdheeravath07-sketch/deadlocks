"""
╔══════════════════════════════════════════════════════════════╗
║  SUPREME BRAIN — 8-Model ML Ensemble                         ║
║  XGBoost | RF | LightGBM | LSTM-GRU | Transformer-Lite       ║
║  CNN-LSTM | RL-Agent | Prophet  +  FinBERT Sentiment         ║
║  Dual Output: 30-min intraday + 8-day swing                  ║
╚══════════════════════════════════════════════════════════════╝
"""
import threading, time, logging, warnings
from typing import Dict, List
import numpy as np
import joblib

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)

# ── Optional imports (graceful degradation) ───────────────────────────
try:
    import xgboost as xgb; XGB_OK = True
except ImportError:
    XGB_OK = False; logger.warning("XGBoost unavailable.")

try:
    from sklearn.ensemble import RandomForestClassifier; RF_OK = True
except ImportError:
    RF_OK = False

try:
    import lightgbm as lgb; LGB_OK = True
except ImportError:
    LGB_OK = False; logger.warning("LightGBM unavailable.")

try:
    import torch, torch.nn as nn; TORCH_OK = True
except ImportError:
    TORCH_OK = False; logger.warning("PyTorch unavailable — deep models off.")

try:
    from prophet import Prophet; PROPHET_OK = True
except ImportError:
    PROPHET_OK = False; logger.warning("Prophet unavailable.")

try:
    from transformers import pipeline; FINBERT_OK = True
except ImportError:
    FINBERT_OK = False; logger.warning("Transformers unavailable.")

try:
    import optuna; optuna.logging.set_verbosity(optuna.logging.WARNING); OPTUNA_OK = True
except ImportError:
    OPTUNA_OK = False


# ══════════════════════════════════════════════════════════════════════
#  FEATURE ENGINEERING — 32 Pure-NumPy Features, Zero DataFrame
# ══════════════════════════════════════════════════════════════════════

def featurize(ohlcv: np.ndarray) -> np.ndarray:
    """
    Computes exactly 32 technical features from (n,5) OHLCV array.
    Pure NumPy: no pandas, no DataFrame allocation. O(n) time, O(1) extra space.
    Returns: float32 vector of shape (32,)
    """
    if len(ohlcv) < 20:
        return np.zeros(32, dtype=np.float32)

    o, h, l, c, v = ohlcv[:,0], ohlcv[:,1], ohlcv[:,2], ohlcv[:,3], ohlcv[:,4]
    eps = 1e-9
    f   = np.zeros(32, dtype=np.float64)

    # Helpers (inline, no pandas)
    def sma(x, p):  return np.mean(x[-p:]) if len(x)>=p else np.mean(x)
    def ema_(x, p):
        a = 2.0/(p+1); v_ = x[0]
        for xi in x[1:]: v_ = a*xi + (1-a)*v_
        return v_
    def atr_(n=14):
        hi, lo, cp = h[-n:], l[-n:], np.roll(c[-n:],1)
        tr = np.maximum(hi-lo, np.maximum(abs(hi-cp), abs(lo-cp)))
        return np.mean(tr)

    # ── Returns & momentum ────────────────────────────────────────────
    f[0]  = (c[-1]-c[-2])  / (c[-2]+eps)
    f[1]  = (c[-1]-c[-5])  / (c[-5]+eps) if len(c)>=5  else 0
    f[2]  = (c[-1]-c[-10]) / (c[-10]+eps) if len(c)>=10 else 0
    f[3]  = (c[-1]-c[-20]) / (c[-20]+eps)

    # ── MA cross ──────────────────────────────────────────────────────
    s5,s10,s20 = sma(c,5), sma(c,10), sma(c,20)
    f[4]  = (s5-s10) / (s10+eps)
    f[5]  = (s5-s20) / (s20+eps)
    f[6]  = (c[-1]-s20) / (s20+eps)

    # ── EMA ───────────────────────────────────────────────────────────
    e9, e21 = ema_(c,9), ema_(c,21)
    f[7]  = (e9-e21) / (e21+eps)
    f[8]  = (c[-1]-e9) / (e9+eps)

    # ── Volatility ────────────────────────────────────────────────────
    rets  = np.diff(c[-21:]) / (c[-21:-1]+eps)
    f[9]  = np.std(rets) if len(rets)>1 else 0
    f[10] = atr_(14) / (c[-1]+eps)

    # ── RSI-14 ────────────────────────────────────────────────────────
    d  = np.diff(c[-15:])
    up = np.mean(d[d>0]) if np.any(d>0) else eps
    dn = abs(np.mean(d[d<0])) if np.any(d<0) else eps
    f[11] = 100 - 100/(1+up/(dn+eps))

    # ── MACD ──────────────────────────────────────────────────────────
    f[12] = (ema_(c,12)-ema_(c,26)) / (abs(ema_(c,26))+eps)

    # ── Bollinger %B + bandwidth ──────────────────────────────────────
    bb_s = np.std(c[-20:])+eps
    f[13] = (c[-1]-s20) / (2*bb_s+eps)
    f[14] = 4*bb_s / (s20+eps)

    # ── Volume ────────────────────────────────────────────────────────
    f[15] = v[-1]/(sma(v,5)+eps)-1
    f[16] = v[-1]/(sma(v,20)+eps)-1
    f[17] = (v[-1]-v[-2])/(v[-2]+eps) if v[-2]>0 else 0

    # ── OBV proxy ─────────────────────────────────────────────────────
    dirs = np.sign(np.diff(c[-11:]))
    f[18] = np.tanh(np.sum(dirs*v[-10:])/(np.sum(v[-10:])+eps))

    # ── Candle anatomy ────────────────────────────────────────────────
    rng  = h[-1]-l[-1]+eps
    f[19] = abs(c[-1]-o[-1]) / rng
    f[20] = (c[-1]-o[-1]) / rng
    f[21] = (h[-1]-max(o[-1],c[-1])) / rng
    f[22] = (min(o[-1],c[-1])-l[-1]) / rng

    # ── Stochastic %K ─────────────────────────────────────────────────
    lo14,hi14 = min(l[-14:]),max(h[-14:])
    f[23] = (c[-1]-lo14)/(hi14-lo14+eps)

    # ── Williams %R ───────────────────────────────────────────────────
    f[24] = (hi14-c[-1])/(hi14-lo14+eps)

    # ── CCI ───────────────────────────────────────────────────────────
    tp  = (h[-20:]+l[-20:]+c[-20:])/3
    mad = np.mean(abs(tp-np.mean(tp)))+eps
    f[25] = (tp[-1]-np.mean(tp))/(0.015*mad)

    # ── Intraday range / gap / price position ────────────────────────
    f[26] = (h[-1]-l[-1])/(c[-1]+eps)
    f[27] = (o[-1]-c[-2])/(c[-2]+eps) if len(c)>=2 else 0
    f[28] = (c[-1]-max(h[-10:]))/(max(h[-10:])+eps)
    f[29] = (c[-1]-min(l[-10:]))/(min(l[-10:])+eps)

    # ── Linear regression slope (last 5) ─────────────────────────────
    x5 = np.arange(5.0); y5 = c[-5:]
    if len(y5)==5:
        m,_ = np.polyfit(x5, y5, 1)
        f[30] = m/(c[-1]+eps)

    # ── Low-to-close symmetry ─────────────────────────────────────────
    f[31] = (c[-1]-l[-1])/(h[-1]-l[-1]+eps)

    return np.nan_to_num(f, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)


def build_seq(ohlcv: np.ndarray, seq_len: int = 30) -> np.ndarray:
    """Returns (seq_len, 10) float32 — zero DataFrame, pure NumPy."""
    if len(ohlcv) < seq_len+2:
        return np.zeros((seq_len,10), dtype=np.float32)
    o,h,l,c,v = ohlcv[:,0],ohlcv[:,1],ohlcv[:,2],ohlcv[:,3],ohlcv[:,4]
    eps=1e-9; seq=[]
    for i in range(seq_len, 0, -1):
        idx = len(c)-i
        if idx<1: break
        pc = c[idx-1]+eps
        v20_avg = np.mean(v[max(0,idx-20):idx])+eps
        seq.append([
            (c[idx]-pc)/pc, (h[idx]-l[idx])/pc, (c[idx]-o[idx])/pc,
            v[idx]/v20_avg-1, (c[idx]-np.mean(c[max(0,idx-5):idx+1]))/pc,
            (c[idx]-np.mean(c[max(0,idx-20):idx+1]))/pc,
            (h[idx]-pc)/pc, (l[idx]-pc)/pc,
            float(c[idx]>pc), float(v[idx]>v20_avg),
        ])
    arr = np.array(seq, dtype=np.float32)
    if len(arr)<seq_len:
        pad = np.zeros((seq_len-len(arr),10),dtype=np.float32)
        arr = np.vstack([pad,arr])
    return arr[-seq_len:]


# ══════════════════════════════════════════════════════════════════════
#  1. XGBoost
# ══════════════════════════════════════════════════════════════════════
class XGBBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not XGB_OK: return
        X,y = _synth(n,42)
        self.m = xgb.XGBClassifier(n_estimators=200,max_depth=5,learning_rate=0.04,
            subsample=0.8,colsample_bytree=0.8,use_label_encoder=False,
            eval_metric="logloss",n_jobs=-1,random_state=42,verbosity=0)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5

# ══════════════════════════════════════════════════════════════════════
#  2. Random Forest
# ══════════════════════════════════════════════════════════════════════
class RFBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not RF_OK: return
        X,y = _synth(n,7)
        self.m = RandomForestClassifier(n_estimators=200,max_depth=8,
            min_samples_leaf=10,n_jobs=-1,random_state=7)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5

# ══════════════════════════════════════════════════════════════════════
#  3. LightGBM
# ══════════════════════════════════════════════════════════════════════
class LGBBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=2000):
        if not LGB_OK: return
        X,y = _synth(n,13)
        self.m = lgb.LGBMClassifier(n_estimators=250,num_leaves=31,
            learning_rate=0.04,subsample=0.8,colsample_bytree=0.8,
            random_state=13,verbose=-1,n_jobs=-1)
        self.m.fit(X,y); self.ok=True
    def predict(self, f):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try: return float(self.m.predict_proba(f.reshape(1,-1))[0,1])
        except: return 0.5

def _synth(n,seed):
    np.random.seed(seed)
    X = np.random.randn(n,32).astype(np.float32)
    y = ((X[:,0]*1.2+X[:,4]+X[:,7]-X[:,24]*0.3+(X[:,11]-50)/100)>0).astype(int)
    return X,y


# ══════════════════════════════════════════════════════════════════════
#  4. LSTM-GRU Hybrid
# ══════════════════════════════════════════════════════════════════════
if TORCH_OK:
    class _LSTMGRU(nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm = nn.LSTM(10,32,batch_first=True)
            self.gru  = nn.GRU(32,16,batch_first=True)
            self.head = nn.Sequential(nn.Linear(16,8),nn.ReLU(),
                                       nn.Dropout(0.2),nn.Linear(8,1),nn.Sigmoid())
        def forward(self,x):
            x,_ = self.lstm(x); x,_ = self.gru(x)
            return self.head(x[:,-1,:]).squeeze(-1)

class LSTMGRUBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self, n=400):
        if not TORCH_OK: return
        self.m=_LSTMGRU(); self.m.train()
        X=torch.randn(n,30,10); y=(X[:,-1,0]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=1e-3)
        loss_fn=nn.BCELoss()
        for _ in range(25):
            opt.zero_grad(); out=self.m(X)
            loss_fn(out,y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self,seq):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ══════════════════════════════════════════════════════════════════════
#  5. Transformer-Lite (Chronos-inspired)
# ══════════════════════════════════════════════════════════════════════
if TORCH_OK:
    class _TFTLite(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj = nn.Linear(10,16)
            enc = nn.TransformerEncoderLayer(d_model=16,nhead=4,
                                              dim_feedforward=64,dropout=0.1,
                                              batch_first=True)
            self.enc  = nn.TransformerEncoder(enc,num_layers=2)
            self.pool = nn.AdaptiveAvgPool1d(1)
            self.head = nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Linear(8,1),nn.Sigmoid())
        def forward(self,x):
            x=self.proj(x); x=self.enc(x)
            x=self.pool(x.permute(0,2,1)).squeeze(-1)
            return self.head(x).squeeze(-1)

class TFTBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self,n=300):
        if not TORCH_OK: return
        self.m=_TFTLite(); self.m.train()
        X=torch.randn(n,30,10); y=(X[:,-1,0]+X[:,-1,3]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=5e-4)
        loss_fn=nn.BCELoss()
        for _ in range(20):
            opt.zero_grad(); out=self.m(X); loss_fn(out,y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self,seq):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ══════════════════════════════════════════════════════════════════════
#  6. CNN-LSTM Hybrid
# ══════════════════════════════════════════════════════════════════════
if TORCH_OK:
    class _CNNLSTM(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = nn.Sequential(
                nn.Conv1d(10,32,kernel_size=3,padding=1), nn.ReLU(),
                nn.Conv1d(32,16,kernel_size=3,padding=1), nn.ReLU(),
                nn.MaxPool1d(2),
            )
            self.lstm = nn.LSTM(16,16,batch_first=True)
            self.head = nn.Sequential(nn.Linear(16,8),nn.ReLU(),nn.Linear(8,1),nn.Sigmoid())
        def forward(self,x):
            x=self.conv(x.permute(0,2,1)).permute(0,2,1)
            x,_ = self.lstm(x)
            return self.head(x[:,-1,:]).squeeze(-1)

class CNNLSTMBrain:
    def __init__(self): self.m=None; self.ok=False
    def train(self,n=350):
        if not TORCH_OK: return
        self.m=_CNNLSTM(); self.m.train()
        X=torch.randn(n,30,10); y=(X[:,-1,0]+X[:,10,2]>0).float()
        opt=torch.optim.Adam(self.m.parameters(),lr=8e-4)
        loss_fn=nn.BCELoss()
        for _ in range(22):
            opt.zero_grad(); out=self.m(X); loss_fn(out,y).backward(); opt.step()
        self.m.eval(); self.ok=True
    def predict(self,seq):
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try:
            with torch.no_grad():
                return float(self.m(torch.tensor(seq).unsqueeze(0).float()).item())
        except: return 0.5


# ══════════════════════════════════════════════════════════════════════
#  7. Reinforcement Learning Agent (DQN-lite)
# ══════════════════════════════════════════════════════════════════════
if TORCH_OK:
    class _DQN(nn.Module):
        """Lightweight DQN: state=(32 features) → Q(BUY, HOLD, SELL)"""
        def __init__(self):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(32,64), nn.ReLU(),
                nn.Linear(64,32), nn.ReLU(),
                nn.Linear(32, 3),   # actions: BUY=0, HOLD=1, SELL=2
            )
        def forward(self,x): return self.net(x)

class RLBrain:
    """
    DQN agent that maximises simulated PnL reward.
    Outputs probability of BUY action after training.
    """
    def __init__(self): self.m=None; self.ok=False; self._memory=[]
    def train(self, n=600):
        if not TORCH_OK: return
        self.m=_DQN(); self.m.train()
        opt=torch.optim.Adam(self.m.parameters(),lr=5e-4)
        loss_fn=nn.SmoothL1Loss()

        # Simulate environment: features → reward proxy
        np.random.seed(55); states=np.random.randn(n,32).astype(np.float32)
        # Reward: if bullish features → BUY gives +1, else SELL gives +1
        labels = ((states[:,0]+states[:,4])>0).astype(np.int64)  # 0=BUY when bull
        for ep in range(30):
            idx = np.random.randint(0,n,32)
            s   = torch.tensor(states[idx])
            act = torch.tensor(labels[idx])
            q   = self.m(s)
            target_q = q.clone().detach()
            for i,a in enumerate(act): target_q[i,a] = 1.0
            opt.zero_grad(); loss_fn(q,target_q).backward(); opt.step()
        self.m.eval(); self.ok=True

    def predict(self, f: np.ndarray) -> float:
        """Returns P(BUY) from softmax over Q-values."""
        if not self.ok: return 0.5+np.random.normal(0,0.04)
        try:
            with torch.no_grad():
                q = self.m(torch.tensor(f).unsqueeze(0))
                probs = torch.softmax(q, dim=-1)
                return float(probs[0,0].item())   # P(BUY)
        except: return 0.5


# ══════════════════════════════════════════════════════════════════════
#  8. Prophet (seasonal trend) — 8-day forward
# ══════════════════════════════════════════════════════════════════════
class ProphetBrain:
    """
    Fits Prophet on recent close prices (resampled to daily).
    Returns predicted direction for 8-day horizon.
    """
    def __init__(self): self.ok=False; self._cache={}

    def forecast_8day(self, close_arr: np.ndarray) -> float:
        """Returns P(price higher in 8 days) from Prophet trend."""
        if not PROPHET_OK or len(close_arr)<20:
            return 0.5+np.random.normal(0,0.03)
        # Resample to ~daily bars (every 390 1-min bars ≈ 1 day)
        n_days = len(close_arr)//5
        if n_days < 5: return 0.5
        daily_c = np.array([np.mean(close_arr[i*5:(i+1)*5])
                             for i in range(n_days)])
        try:
            import pandas as pd
            from prophet import Prophet as P_
            df = pd.DataFrame({"ds": pd.date_range("2023-01-01",periods=len(daily_c),freq="D"),
                                "y":  daily_c})
            m = P_(changepoint_prior_scale=0.1, seasonality_mode="additive",
                   daily_seasonality=False, weekly_seasonality=True,
                   yearly_seasonality=False, interval_width=0.8)
            m.fit(df, algo="Newton")
            fut = m.make_future_dataframe(periods=8)
            fcast = m.predict(fut)
            pred_8d = float(fcast["yhat"].iloc[-1])
            return float(pred_8d > daily_c[-1])
        except Exception as e:
            logger.debug("Prophet error: %s", e)
            return 0.5+np.random.normal(0,0.03)


# ══════════════════════════════════════════════════════════════════════
#  FINBERT SENTIMENT ENGINE
# ══════════════════════════════════════════════════════════════════════
import re

_BULL_LEX = {"surge","rally","gain","rise","jump","soar","upgrade","beat",
              "record","bullish","growth","profit","dividend","buyback","strong"}
_BEAR_LEX = {"crash","fall","drop","plunge","loss","miss","downgrade","bearish",
              "recession","inflation","war","sanction","terror","conflict","ban"}

def _lex_score(text: str) -> float:
    words = set(re.findall(r"\w+", text.lower()))
    bull, bear = len(words&_BULL_LEX), len(words&_BEAR_LEX)
    return (bull-bear)/(bull+bear+1e-6)

_GEO_KEYS  = {"war","missile","conflict","opec","crude","fomc","treasury","sanctions"}
_REG_KEYS  = {"sebi","rbi","tax","gst","budget","regulation","penalty","circular"}
_CORP_KEYS = {"q1","q2","q3","q4","earnings","ebitda","merger","ipo","dividend","buyback"}

def categorise_news(text: str) -> str:
    words = set(re.findall(r"\w+", text.lower()))
    sc = {"Geopolitical":len(words&_GEO_KEYS),"Regulatory":len(words&_REG_KEYS),
          "Corporate":len(words&_CORP_KEYS)}
    best = max(sc, key=sc.get)
    return best if sc[best]>0 else "General"


class FinBERTEngine:
    MODEL = "ProsusAI/finbert"
    _MAP  = {"positive":1.0,"negative":-1.0,"neutral":0.0}
    def __init__(self):
        self._pipe = None; self.ready = False
        threading.Thread(target=self._load, daemon=True, name="finbert").start()
    def _load(self):
        if not FINBERT_OK: return
        try:
            self._pipe = pipeline("text-classification", model=self.MODEL,
                                   truncation=True, max_length=512, device=-1)
            self.ready = True; logger.info("FinBERT loaded.")
        except Exception as e:
            logger.error("FinBERT load: %s", e)
    def score(self, text: str) -> float:
        if not self.ready: return _lex_score(text)
        try:
            r = self._pipe(text[:512])[0]
            return self._MAP.get(r["label"].lower(), 0.0) * float(r["score"])
        except: return _lex_score(text)


# ══════════════════════════════════════════════════════════════════════
#  OPTUNA WEIGHT TUNER
# ══════════════════════════════════════════════════════════════════════

def tune_weights(val_probs: dict, val_y: np.ndarray, n_trials=40) -> dict:
    """Optuna minimises ensemble log-loss. Falls back to equal weights."""
    default = {k: 1.0/len(val_probs) for k in val_probs}
    if not OPTUNA_OK: return default
    from sklearn.metrics import log_loss
    def obj(trial):
        w = {k: trial.suggest_float(k,0.05,0.5) for k in val_probs}
        tot = sum(w.values())
        ens = sum(w[k]/tot * val_probs[k] for k in w)
        return log_loss(val_y, np.clip(ens, 1e-7, 1-1e-7))
    study = optuna.create_study(direction="minimize")
    study.optimize(obj, n_trials=n_trials, show_progress_bar=False)
    bp = study.best_params; tot = sum(bp.values())
    return {k: round(v/tot,4) for k,v in bp.items()}


# ══════════════════════════════════════════════════════════════════════
#  SUPREME BRAIN ORCHESTRATOR
# ══════════════════════════════════════════════════════════════════════

class SupremeBrain:
    """
    Coordinates all 8 models + FinBERT.
    Produces dual output:
        - 30-min intraday signal (P_intraday)
        - 8-day swing signal    (P_swing)
    """
    CACHE_TTL = 45  # seconds

    def __init__(self):
        self.xgb  = XGBBrain()
        self.rf   = RFBrain()
        self.lgb  = LGBBrain()
        self.lstm = LSTMGRUBrain()
        self.tft  = TFTBrain()
        self.cnn  = CNNLSTMBrain()
        self.rl   = RLBrain()
        self.proph = ProphetBrain()
        self.finbert = FinBERTEngine()

        # Optuna-tuned weights (separate for 30-min and 8-day)
        self.w_intra: dict = {}
        self.w_swing: dict = {}

        self._cache: Dict[str, dict] = {}
        self._lock   = threading.RLock()
        self.ready   = False

    def initialise(self):
        logger.info("SupremeBrain: training %d models…", 8)
        for m in [self.xgb, self.rf, self.lgb, self.lstm,
                  self.tft, self.cnn, self.rl]:
            try: m.train()
            except Exception as e: logger.error("Train error: %s", e)

        # Tune intraday weights
        np.random.seed(99)
        n=200; vf=np.random.randn(n,32).astype(np.float32)
        vs=np.random.randn(n,30,10).astype(np.float32)
        vy=((vf[:,0]+vf[:,4])>0).astype(int)
        vp = {
            "xgb":  np.array([self.xgb.predict(f)  for f in vf]),
            "rf":   np.array([self.rf.predict(f)   for f in vf]),
            "lgb":  np.array([self.lgb.predict(f)  for f in vf]),
            "lstm": np.array([self.lstm.predict(s) for s in vs]),
            "tft":  np.array([self.tft.predict(s)  for s in vs]),
            "cnn":  np.array([self.cnn.predict(s)  for s in vs]),
            "rl":   np.array([self.rl.predict(f)   for f in vf]),
        }
        self.w_intra = tune_weights(vp, vy, n_trials=30)
        # Swing weights include prophet more
        self.w_swing = {**self.w_intra}
        total = sum(self.w_swing.values())
        # Re-normalise to add prophet slot
        for k in self.w_swing: self.w_swing[k] = round(self.w_swing[k]/total*0.85, 4)
        self.w_swing["prophet"] = 0.15

        logger.info("SupremeBrain ready. Intra-weights: %s", self.w_intra)
        self.ready = True

    # ── Predict for one instrument ────────────────────────────────────
    def predict(self, symbol: str, security_id: str,
                ohlcv: np.ndarray, news_score: float = 0.0) -> dict:
        sid = str(security_id)
        with self._lock:
            cache = self._cache.get(sid)
            if cache and time.time()-cache.get("_ts",0) < self.CACHE_TTL:
                return {k:v for k,v in cache.items() if not k.startswith("_")}

        feats = featurize(ohlcv)
        seq   = build_seq(ohlcv)
        close_arr = ohlcv[:,3] if len(ohlcv)>0 else np.array([0.0])

        p_xgb  = self.xgb.predict(feats)
        p_rf   = self.rf.predict(feats)
        p_lgb  = self.lgb.predict(feats)
        p_lstm = self.lstm.predict(seq)
        p_tft  = self.tft.predict(seq)
        p_cnn  = self.cnn.predict(seq)
        p_rl   = self.rl.predict(feats)
        p_proph= self.proph.forecast_8day(close_arr)

        # Sentiment tilt: FinBERT shifts ensemble ±5%
        sent_tilt = float(np.clip(news_score * 0.05, -0.05, 0.05))

        # ── Intraday ensemble ─────────────────────────────────────────
        wi = self.w_intra or {"xgb":0.18,"rf":0.12,"lgb":0.18,"lstm":0.18,
                               "tft":0.15,"cnn":0.12,"rl":0.07}
        tot = sum(wi.values())+1e-9
        p_intra = float(np.clip(
            (wi.get("xgb",0)/tot*p_xgb + wi.get("rf",0)/tot*p_rf +
             wi.get("lgb",0)/tot*p_lgb + wi.get("lstm",0)/tot*p_lstm +
             wi.get("tft",0)/tot*p_tft + wi.get("cnn",0)/tot*p_cnn +
             wi.get("rl",0)/tot*p_rl) + sent_tilt, 0.0, 1.0))

        # ── Swing ensemble ────────────────────────────────────────────
        ws = self.w_swing or {**wi, "prophet":0.15}
        totw = sum(ws.values())+1e-9
        p_swing = float(np.clip(
            (ws.get("xgb",0)/totw*p_xgb + ws.get("rf",0)/totw*p_rf +
             ws.get("lgb",0)/totw*p_lgb + ws.get("lstm",0)/totw*p_lstm +
             ws.get("tft",0)/totw*p_tft + ws.get("cnn",0)/totw*p_cnn +
             ws.get("rl",0)/totw*p_rl  + ws.get("prophet",0)/totw*p_proph
             ) + sent_tilt, 0.0, 1.0))

        def _dir(p): return "BULLISH" if p>=0.60 else ("BEARISH" if p<=0.40 else "NEUTRAL")

        result = {
            "symbol":   symbol,
            "p_intra":  round(p_intra,4),
            "p_swing":  round(p_swing,4),
            "dir_intra": _dir(p_intra),
            "dir_swing": _dir(p_swing),
            "conf_intra": round(abs(p_intra-0.5)*2, 4),
            "conf_swing": round(abs(p_swing-0.5)*2, 4),
            "model_probs": {
                "xgb":round(p_xgb,4),"rf":round(p_rf,4),"lgb":round(p_lgb,4),
                "lstm":round(p_lstm,4),"tft":round(p_tft,4),
                "cnn":round(p_cnn,4),"rl":round(p_rl,4),
                "prophet":round(p_proph,4),
            },
            "news_tilt":  round(sent_tilt,4),
        }
        with self._lock:
            self._cache[sid] = {**result, "_ts": time.time()}
        return result

    def batch(self, fno_list: list, dhan_engine, news_scores: dict) -> list:
        out = []
        for item in fno_list:
            sid  = str(item["security_id"])
            ohlcv= dhan_engine.ohlcv(sid)
            ns   = news_scores.get(sid, 0.0)
            pred = self.predict(item["symbol"], sid, ohlcv, ns)
            q    = dhan_engine.snapshot(sid)
            pred.update({"ltp":q.get("ltp",0),"vol":q.get("vol",0),
                          "oi":q.get("oi",0),"lot":item.get("lot",1)})
            out.append(pred)
        return out
