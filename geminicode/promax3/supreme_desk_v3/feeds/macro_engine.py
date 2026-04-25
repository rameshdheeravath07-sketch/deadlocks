"""feeds/macro_engine.py — macro gate evaluator (unchanged from v2)."""
import time,threading,logging,warnings
from collections import deque
import numpy as np

log=logging.getLogger("MacroEngine")
_YF_PRICES={}; _YF_LOCK=threading.Lock()


class MacroEngine:
    POLL=60
    def __init__(self,brent_max=90.0,usdinr_max=84.5,gift_premium_min=-0.5):
        self.brent_max=brent_max; self.usdinr_max=usdinr_max
        self._bufs={"brent":deque(maxlen=200),"usdinr":deque(maxlen=200),
                    "nifty":deque(maxlen=200)}
        self.latest={"brent":82.0,"usdinr":83.5,"nifty":22500.0}
        self.macro_ok=True; self.signals={}
        self._lock=threading.RLock(); self._running=False

    def start(self):
        self._running=True
        threading.Thread(target=self._loop,daemon=True,name="Macro").start()
        log.info("MacroEngine started.")

    def stop(self): self._running=False

    def update_brent(self,price):
        with self._lock:
            self.latest["brent"]=price; self._bufs["brent"].append(price)
            self._evaluate()

    def update_usdinr(self,price):
        with self._lock:
            self.latest["usdinr"]=price; self._bufs["usdinr"].append(price)
            self._evaluate()

    def update_nifty(self,price):
        with self._lock:
            self.latest["nifty"]=price; self._bufs["nifty"].append(price)
            self._evaluate()

    def _loop(self):
        while self._running:
            with self._lock:
                with _YF_LOCK: yf=dict(_YF_PRICES)
                if yf.get("CRUDEOIL"):
                    self.latest["brent"]=float(yf["CRUDEOIL"])
                    self._bufs["brent"].append(self.latest["brent"])
                if yf.get("USDINR"):
                    self.latest["usdinr"]=float(yf["USDINR"])
                    self._bufs["usdinr"].append(self.latest["usdinr"])
                for k in ("brent","usdinr","nifty"):
                    v=self.latest.get(k,0)
                    if v: self._bufs[k].append(v)
                self._evaluate()
            time.sleep(self.POLL)

    def _evaluate(self):
        brent=self.latest.get("brent",82.0); usdinr=self.latest.get("usdinr",83.5)
        nifty=self.latest.get("nifty",22500.0)
        brent_ok=bool(brent<self.brent_max); usdinr_ok=bool(usdinr<self.usdinr_max)
        nb=np.array(list(self._bufs["nifty"]))
        if len(nb)>=2:
            roc50=float((nb[-1]-nb[-min(50,len(nb))])/(nb[-min(50,len(nb))]+1e-8))
            if np.isnan(roc50): roc50=0.0
        else: roc50=0.0
        nifty_ok=bool(roc50>=0)
        bb=np.array(list(self._bufs["brent"]))
        n_corr=min(len(bb),len(nb),30)
        if n_corr>=5:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",RuntimeWarning)
                raw_corr=np.corrcoef(bb[-n_corr:],nb[-n_corr:])[0,1]
            corr=float(np.nan_to_num(raw_corr,nan=0.0))
        else: corr=0.0
        gates=int(brent_ok)+int(usdinr_ok)+int(nifty_ok)
        macro_ok=bool(gates>=2 and corr<=0.65)
        def _d(ok): return "[^]" if ok else "[v]"
        self.macro_ok=macro_ok
        self.signals={
            "brent":float(brent),"brent_ok":brent_ok,"brent_dir":_d(brent<84),
            "usdinr":float(usdinr),"usdinr_ok":usdinr_ok,"usdinr_dir":_d(usdinr<84),
            "nifty":float(nifty),"nifty_ok":nifty_ok,"nifty_dir":_d(nifty_ok),
            "nifty_roc50":round(roc50*100,3),"gates_passed":gates,
            "corr_risk":round(corr,3),"macro_ok":macro_ok,
            "macro_verdict":"CLEAR" if macro_ok else "BLOCKED",
        }

    def get_signals(self):
        with self._lock:
            return dict(self.signals) if self.signals else {"macro_ok":True,"macro_verdict":"LOADING"}
