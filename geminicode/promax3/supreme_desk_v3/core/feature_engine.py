"""core/feature_engine.py — 32 pure-NumPy features (unchanged from v2)."""
import numpy as np
from core.ring_buffer import RingBuffer

_EPS = 1e-9

def _ema(arr, span):
    if len(arr)<2: return float(arr[-1]) if len(arr) else 0.0
    k=2.0/(span+1); v=float(arr[0])
    for x in arr[1:]: v=x*k+v*(1-k)
    return v

def _rsi(c, p=14):
    if len(c)<p+1: return 50.0
    d=np.diff(c[-(p+1):]).astype("f4")
    up=np.where(d>0,d,0.0).mean()+_EPS
    dn=np.where(d<0,-d,0.0).mean()+_EPS
    return 100.0-100.0/(1.0+up/dn)

def _atr(buf, p=14):
    n=min(len(buf),p+1)
    if n<2: return 0.0
    return float(np.abs(np.diff(buf[-n:]["ltp"])).mean())

def _vwap(buf):
    lt=buf["ltp"].astype("f8"); vo=buf["vol"].astype("f8")
    return float((lt*vo).sum()/(vo.sum()+_EPS))

def featurize(ring: RingBuffer, macro_crude=0.0, macro_usdinr=0.0) -> np.ndarray:
    feat=np.zeros(32,dtype=np.float32)
    snap=ring.snapshot(); n=len(snap)
    if n<5: return feat
    ltp=snap["ltp"]; vol=snap["vol"]; oi=snap["oi"]
    bid=float(snap[-1]["bid"]); ask=float(snap[-1]["ask"]); cur=float(ltp[-1])
    feat[0]=cur; feat[1]=_ema(ltp,9); feat[2]=_ema(ltp,21); feat[3]=_ema(ltp,55)
    feat[4]=(cur-feat[2])/(feat[2]+_EPS); feat[5]=(feat[1]-feat[3])/(feat[3]+_EPS)
    feat[6]=float(ltp[-min(n,5):].max()-ltp[-min(n,5):].min())
    feat[7]=float(np.log(cur/(float(ltp[0])+_EPS)+_EPS))
    feat[8]=(cur-float(ltp[-min(n,20):].mean()))/(float(ltp[-min(n,20):].mean())+_EPS)
    feat[9]=float(vol[-1]); feat[10]=float(vol[-min(n,20):].mean()+_EPS)
    feat[11]=feat[9]/feat[10]; feat[12]=float(np.log(feat[11]+_EPS))
    feat[13]=float(vol[-min(n,5):].sum()); feat[14]=float(_vwap(snap[-min(n,50):]))
    feat[15]=_rsi(ltp,14); feat[16]=_rsi(ltp,7)
    ema12=_ema(ltp,12); ema26=_ema(ltp,26)
    feat[17]=ema12-ema26; feat[18]=feat[17]-_ema(ltp[-9:],9); feat[19]=_atr(snap,14)
    feat[20]=(cur-feat[14])/(feat[14]+_EPS)
    feat[21]=bid; feat[22]=ask; mid=(bid+ask)/2.0+_EPS; feat[23]=(ask-bid)/mid*10_000.0
    feat[24]=float(oi[-1]) if len(oi) else 0.0
    feat[25]=(float(oi[-1])-float(oi[0]))/(float(oi[0])+_EPS) if n>1 else 0.0
    feat[26]=float(oi[-min(n,20):].mean()) if n else 0.0
    feat[27]=macro_crude; feat[28]=macro_usdinr
    if n>1:
        rets=np.diff(np.log(ltp[-min(n,30):]+_EPS))
        feat[29]=float(rets.std()); feat[30]=float(np.abs(rets).mean())
    hi=float(ltp[-min(n,50):].max())+_EPS; lo=float(ltp[-min(n,50):].min())
    feat[31]=(cur-lo)/(hi-lo+_EPS)
    return feat

def build_seq(ring: RingBuffer, steps=30, width=10) -> np.ndarray:
    snap=ring.snapshot(); n=len(snap)
    seq=np.zeros((steps,width),dtype=np.float32)
    if n<5: return seq
    ltp=snap["ltp"]; vol=snap["vol"]; oi=snap["oi"]
    for i in range(min(steps,n)):
        idx=n-steps+i if n>=steps else i
        if idx<0: continue
        cur=float(ltp[idx]); prev=float(ltp[max(0,idx-1)])
        seq[i,0]=cur; seq[i,1]=(cur-prev)/(prev+_EPS)
        seq[i,2]=float(vol[idx]); seq[i,3]=float(oi[idx])
        seq[i,4]=_ema(ltp[max(0,idx-9):idx+1],9)
        seq[i,5]=_ema(ltp[max(0,idx-20):idx+1],21)
        seq[i,6]=_rsi(ltp[max(0,idx-15):idx+1],min(14,max(2,idx)))
        seq[i,7]=float(np.log(cur/(float(ltp[0])+_EPS)+_EPS))
        seq[i,8]=0.0; seq[i,9]=0.0
    return seq
