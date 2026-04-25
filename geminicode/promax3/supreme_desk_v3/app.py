"""
app.py — Supreme Desk v3.0 main application
v3 additions:
  - HistoricalLoader: 5yr daily + 1-min cache via DhanHQ
  - OptionChainEngine: PCR/MaxPain/OI/IVRank every 60s
  - ORBDetector: 9:15-9:30 range + volume breakout alerts
  - SwingScanner: nightly scan + morning alerts
  - MLRetrainer: real 5yr NSE data replaces synthetic
  - NightlyScheduler: coordinates all timed jobs
  + New API routes: /api/option_chain /api/swings /api/orb /api/ml_retrain
"""
import json
import time
import logging
import threading
import multiprocessing as mp

import numpy as np
from flask import Flask, Response, render_template
from flask_caching import Cache
from flask_socketio import SocketIO

from config import cfg
from core.ring_buffer import ring_store as RS
from core.feature_engine import featurize, build_seq
from brain.supreme_brain import brain_process_main
from exit_logic import intraday_exits, swing_exits
import feeds.dhan_feed as dhan_feed
import feeds.news_engine as news_mod
import feeds.macro_engine as macro_engine
import feeds.risk_engine as risk_engine

# v3 imports
from data.historical_loader import HistoricalLoader
from feeds.option_chain import OptionChainEngine
from feeds.orb_detector import ORBDetector
from feeds.swing_scanner import SwingScanner
from feeds.nightly_scheduler import NightlyScheduler
from brain.ml_retrainer import MLRetrainer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
    datefmt="%H:%M:%S")
log = logging.getLogger("App")


# ── FnO Rally Monitor (from v2) ───────────────────────────────────────────────
class FnOMonitor:
    RALLY_PCT = 0.8; INTERVAL = 5
    def __init__(self, watchlist, ring_store, on_rally=None, on_selloff=None):
        self._wl=watchlist; self._rs=ring_store
        self._on_rally=on_rally; self._on_selloff=on_selloff
        self._prev={}; self._lock=threading.Lock()
    def start(self):
        threading.Thread(target=self._loop,daemon=True,name="FnOMon").start()
    def _loop(self):
        import time
        while True:
            for item in self._wl:
                sym=item["symbol"]
                ring=self._rs.get_or_create(sym)
                if ring.n<2: continue
                snap=ring.snapshot()
                cur=float(snap["ltp"][-1])
                with self._lock:
                    prev=self._prev.get(sym,cur)
                    self._prev[sym]=cur
                if prev==0: continue
                pct=(cur-prev)/prev*100
                if pct>=self.RALLY_PCT and self._on_rally:
                    self._on_rally({"symbol":sym,"pct_chg":round(pct,3),"ltp":round(cur,2)})
                elif pct<=-self.RALLY_PCT and self._on_selloff:
                    self._on_selloff({"symbol":sym,"pct_chg":round(pct,3),"ltp":round(cur,2)})
            time.sleep(self.INTERVAL)


class PriorityScheduler:
    TIER1_INTERVAL=5; TIER2_INTERVAL=30
    def __init__(self,watchlist,submit_fn,tier1_size=20,tier2_size=80,
                 tier3_interval=120,score_fn=None):
        self._wl=watchlist; self._fn=submit_fn
        self._t1sz=tier1_size; self._t2sz=tier2_size; self._t3iv=tier3_interval
        self._score=score_fn or (lambda s:0.0)
    def start(self):
        threading.Thread(target=self._loop,daemon=True,name="Scheduler").start()
    def _loop(self):
        import time
        t2c=t3c=0
        while True:
            sids=[str(i["security_id"]) for i in self._wl]
            sids.sort(key=lambda s:-self._score(s))
            t1=sids[:self._t1sz]
            for s in t1:
                sym=next((i["symbol"] for i in self._wl if str(i["security_id"])==s),s)
                self._fn(sym,s)
            t2c+=self.TIER1_INTERVAL
            if t2c>=self.TIER2_INTERVAL:
                t2=sids[self._t1sz:self._t1sz+self._t2sz]
                for s in t2:
                    sym=next((i["symbol"] for i in self._wl if str(i["security_id"])==s),s)
                    self._fn(sym,s)
                t2c=0
            t3c+=self.TIER1_INTERVAL
            if t3c>=self._t3iv:
                t3=sids[self._t1sz+self._t2sz:]
                for s in t3:
                    sym=next((i["symbol"] for i in self._wl if str(i["security_id"])==s),s)
                    self._fn(sym,s)
                t3c=0
            time.sleep(self.TIER1_INTERVAL)


def _sanitize(obj):
    if isinstance(obj,dict): return {k:_sanitize(v) for k,v in obj.items()}
    if isinstance(obj,(list,tuple)): return [_sanitize(i) for i in obj]
    if isinstance(obj,np.integer): return int(obj)
    if isinstance(obj,np.floating): return float(obj) if not np.isnan(obj) else 0.0
    if isinstance(obj,np.ndarray): return obj.tolist()
    return obj


# ── Flask / SocketIO ──────────────────────────────────────────────────────────
app = Flask(__name__)
app.config.update(SECRET_KEY=cfg.SECRET_KEY,
                  CACHE_TYPE="SimpleCache",CACHE_DEFAULT_TIMEOUT=10)
cache    = Cache(app)
socketio = SocketIO(app,async_mode="eventlet",cors_allowed_origins="*",
                    logger=False,engineio_logger=False)

# ── Shared state ──────────────────────────────────────────────────────────────
_signal_registry: dict = {}
_prev_prices:     dict = {}
_sector_cache:    list = []
_geo_alerts:      list = []
_rally_stocks:    dict = {}
_orb_alerts:      list = []   # v3 new
_swing_queue:     list = []   # v3 new
_state_lock       = threading.RLock()
_ready            = False
_news_engine_ref  = None

# ── IPC queues ────────────────────────────────────────────────────────────────
_mp_ctx    = mp.get_context("spawn")
brain_in_q = _mp_ctx.Queue(maxsize=cfg.QUEUE_MAXSIZE)
brain_out_q= _mp_ctx.Queue(maxsize=cfg.QUEUE_MAXSIZE)
brain_stop = _mp_ctx.Event()
brain_proc = None

macro  = macro_engine.MacroEngine(cfg.BRENT_BULLISH_MAX,cfg.USDINR_BULLISH_MAX,cfg.GIFT_PREMIUM_MIN)
risk   = risk_engine.RiskEngine(cfg.BLACK_SWAN_SIGMA,cfg.ANOMALY_CONTAMINATION)


# ── Callbacks ─────────────────────────────────────────────────────────────────
def _on_geo_alert(headline,score):
    alert={"headline":headline,"score":round(score,3),"ts":time.strftime("%H:%M:%S")}
    with _state_lock:
        _geo_alerts.insert(0,alert)
        if len(_geo_alerts)>50: _geo_alerts.pop()
    socketio.emit("geo_alert",alert)
    log.warning("GEO RED ALERT score=%.3f: %s",score,headline)

def _on_fno_rally(alert): socketio.emit("fno_rally",_sanitize(alert))
def _on_fno_selloff(alert): socketio.emit("fno_selloff",_sanitize(alert))
def _on_rally(symbol,score,headline):
    info={"score":round(score,3),"headline":headline,"ts":time.strftime("%H:%M")}
    with _state_lock: _rally_stocks[symbol]=info
    socketio.emit("news_rally",{"symbol":symbol,**info})

# v3 callbacks
def _on_orb_alert(alert):
    with _state_lock:
        _orb_alerts.insert(0,alert)
        if len(_orb_alerts)>50: _orb_alerts.pop()
    socketio.emit("orb_alert",_sanitize(alert))
    log.info("ORB ALERT: %s %s @ %.2f",alert.get("symbol"),alert.get("direction"),alert.get("price"))

def _on_swing_alerts(alerts):
    with _state_lock:
        global _swing_queue
        _swing_queue=alerts
    socketio.emit("swing_alerts",_sanitize(alerts))


# ── Brain consumer ────────────────────────────────────────────────────────────
def _consume_brain():
    while True:
        try: result=brain_out_q.get(timeout=1.0)
        except: continue
        if result is None: break
        sym=result.get("symbol",""); sid=result.get("security_id","")
        conf=result.get("confidence",0.5); dirn=result.get("direction","NEUTRAL")
        b_swan=result.get("black_swan",False); iso=result.get("iso_score",0.0)
        ring=RS.get_or_create(sym) if sym else None
        ltp=float(ring.latest["ltp"]) if ring and ring.n>0 else 0.0
        prev=_prev_prices.get(sid,ltp)
        risk.update(sym,ltp,prev,10000,ltp*0.9997,ltp*1.0003)
        _prev_prices[sid]=ltp
        macro_sigs=macro.get_signals()
        if not macro_sigs.get("macro_ok",True) and dirn=="BULLISH": dirn="MACRO_BLOCKED"
        risk_stat=risk._status()
        if risk_stat["freeze_buy"] and dirn=="BULLISH": dirn="FROZEN"
        intra=intraday_exits(sym,ltp,ring,dirn) if ring else {}
        swing=swing_exits(sym,ltp,ring,dirn) if ring else {}
        rally_tag=""
        with _state_lock:
            if sym in _rally_stocks: rally_tag="NEWS RALLY"
        full={"symbol":sym,"security_id":sid,"ltp":ltp,"direction":dirn,
              "p_intra":round(conf,4),"conf_intra":round(abs(conf-0.5)*2,4),
              "model_votes":result.get("model_votes",{}),"black_swan":b_swan,
              "iso_score":round(iso,4),"rally_tag":rally_tag,
              **intra,"swing":swing,"ts":time.time()}
        with _state_lock: _signal_registry[sid]=full
        socketio.emit("signal_delta",full)
        if b_swan: socketio.emit("black_swan",{"symbol":sym,"iso_score":iso})
        mp_vals=dhan_feed.get_macro()
        macro.update_brent(mp_vals.get("CRUDEOIL",82.0))
        macro.update_usdinr(mp_vals.get("USDINR",83.5))


def _sector_pulse_loop():
    global _sector_cache
    while True:
        time.sleep(5)
        rows=[]
        for sector,sids in cfg.SECTOR_MAP.items():
            changes=[]
            for sid in sids:
                if sid not in RS: continue
                ring=RS.get_or_create(sid)
                if ring.n<2: continue
                snap=ring.snapshot()
                if len(snap)<2: continue
                ltps=snap["ltp"]
                chg=(float(ltps[-1])-float(ltps[0]))/(float(ltps[0])+1e-9)*100
                changes.append(chg)
            avg=float(np.mean(changes)) if changes else 0.0
            rows.append({"sector":sector,"change_pct":round(avg,3),
                         "direction":"UP" if avg>=0 else "DOWN","members":len(changes)})
        rows.sort(key=lambda r:r["change_pct"],reverse=True)
        with _state_lock: _sector_cache=rows
        socketio.emit("sector_pulse",rows)


def _submit_to_brain(symbol,security_id):
    ring=RS.get_or_create(symbol)
    if ring.n<5: return
    feat=featurize(ring,
                   macro_crude=dhan_feed.macro_prices.get("CRUDEOIL",82.0),
                   macro_usdinr=dhan_feed.macro_prices.get("USDINR",83.5))
    seq=build_seq(ring); snap=ring.snapshot(); close=snap["ltp"].astype(np.float32)
    ns=_news_engine_ref.avg_sentiment() if _news_engine_ref else 0.0
    if not brain_in_q.full():
        brain_in_q.put_nowait((symbol,security_id,feat.tobytes(),seq.tobytes(),close.tobytes(),ns))

def _score_fn(sid):
    if sid not in RS: return 0.0
    ring=RS.get_or_create(sid)
    if ring.n<1: return 0.0
    lt=ring.latest
    return float(lt["vol"])*float(lt["oi"]+1)


def _build_payload():
    with _state_lock:
        sigs=list(_signal_registry.values())
        orb_al=list(_orb_alerts[:10])
        sw_q=list(_swing_queue[:10])
    sigs.sort(key=lambda s:(s.get("rally_tag")=="NEWS RALLY",s.get("p_intra",0.5)),reverse=True)
    return {"ts":time.strftime("%H:%M:%S"),"risk":risk._status(),
            "macro":macro.get_signals(),"signals":sigs[:100],
            "sector_pulse":_sector_cache,
            "news":_news_engine_ref.items(30) if _news_engine_ref else [],
            "geo_alerts":_geo_alerts[:10],"rally_stocks":_rally_stocks,
            "orb_alerts":orb_al,          # v3 new
            "swing_alerts":sw_q,          # v3 new
            "ml_ready":True,"sys_ready":_ready,
            "geo_risk":round(_news_engine_ref.geo_risk,3) if _news_engine_ref else 0.0}


# ── Boot ──────────────────────────────────────────────────────────────────────
_hist_loader_ref  = None
_option_chain_ref = None
_orb_ref          = None
_swing_ref        = None
_ml_retrainer_ref = None
_scheduler_ref    = None

def _boot():
    global _news_engine_ref,brain_proc,_ready
    global _hist_loader_ref,_option_chain_ref,_orb_ref,_swing_ref
    global _ml_retrainer_ref,_scheduler_ref

    log.info("="*60)
    log.info(" SUPREME DESK v3.0 BOOT")
    log.info("="*60)

    # 1. BrainProcess
    brain_proc=_mp_ctx.Process(target=brain_process_main,
        args=(brain_in_q,brain_out_q,brain_stop,cfg.BRAIN_WORKERS),
        name="SupremeBrainProcess",daemon=True)
    brain_proc.start()
    log.info("BrainProcess PID=%d",brain_proc.pid)

    threading.Thread(target=_consume_brain,daemon=True,name="BrainConsumer").start()

    # 2. DhanHQ feed
    dhan_feed.start(cfg.DHAN_CLIENT_ID,cfg.DHAN_ACCESS_TOKEN,
                    cfg.FNO_WATCHLIST,cfg.SECTOR_MAP,cfg.MACRO_INSTRUMENTS)

    # 3. Macro engine
    macro.start()

    # 4. News engine
    _news_engine_ref=news_mod.NewsEngine(feeds=cfg.RSS_FEEDS,newsapi_key=cfg.NEWSAPI_KEY,
        geo_alert_thr=cfg.GEO_ALERT_THR,rally_thr=cfg.NEWS_RALLY_THR,
        on_geo_alert=_on_geo_alert,on_rally=_on_rally)
    _news_engine_ref.start()

    # 5. Sector pulse
    threading.Thread(target=_sector_pulse_loop,daemon=True,name="SectorPulse").start()

    # 6. FnO Monitor
    fno_mon=FnOMonitor(cfg.FNO_WATCHLIST,RS,on_rally=_on_fno_rally,on_selloff=_on_fno_selloff)
    fno_mon.start()

    # 7. Priority scheduler
    scheduler=PriorityScheduler(cfg.FNO_WATCHLIST,_submit_to_brain,
        cfg.TIER1_SIZE,cfg.TIER2_SIZE,cfg.TIER3_INTERVAL,_score_fn)
    scheduler.start()

    # ── v3 NEW subsystems ─────────────────────────────────────────────────────

    # 8. Historical Loader — loads cache immediately, refreshes from API
    _hist_loader_ref=HistoricalLoader(
        watchlist     = cfg.FNO_WATCHLIST,
        cache_dir     = cfg.HIST_CACHE_DIR,
        client_id     = cfg.DHAN_CLIENT_ID,
        access_token  = cfg.DHAN_ACCESS_TOKEN,
        hist_years    = cfg.HIST_YEARS)
    _hist_loader_ref.start()

    # 9. Option Chain Engine
    _option_chain_ref=OptionChainEngine(
        watchlist    = cfg.FNO_WATCHLIST,
        client_id    = cfg.DHAN_CLIENT_ID,
        access_token = cfg.DHAN_ACCESS_TOKEN,
        poll_sec     = cfg.OPTION_CHAIN_POLL_SEC,
        emit_fn      = socketio.emit)
    _option_chain_ref.start()

    # 10. ORB Detector
    _orb_ref=ORBDetector(
        watchlist    = cfg.FNO_WATCHLIST,
        ring_store   = RS,
        volume_mult  = cfg.ORB_VOLUME_MULT,
        emit_fn      = _on_orb_alert)
    _orb_ref.start()

    # 11. ML Retrainer
    _ml_retrainer_ref=MLRetrainer(
        hist_loader      = _hist_loader_ref,
        watchlist        = cfg.FNO_WATCHLIST,
        model_cache_dir  = cfg.MODEL_CACHE_DIR,
        brain_in_q       = brain_in_q,
        emit_fn          = socketio.emit)

    # 12. Swing Scanner
    _swing_ref=SwingScanner(
        watchlist          = cfg.FNO_WATCHLIST,
        hist_loader        = _hist_loader_ref,
        consolidation_bars = cfg.SWING_CONSOLIDATION_BARS,
        near_resist_pct    = cfg.SWING_NEAR_RESIST_PCT,
        emit_fn            = _on_swing_alerts)

    # 13. Nightly Scheduler — coordinates all timed jobs
    _scheduler_ref=NightlyScheduler(
        hist_loader      = _hist_loader_ref,
        swing_scanner    = _swing_ref,
        ml_retrainer     = _ml_retrainer_ref,
        hist_update_hour = cfg.HIST_UPDATE_HOUR,
        ml_retrain_hour  = cfg.ML_RETRAIN_HOUR)
    _scheduler_ref.start()

    _ready=True
    log.info("="*60)
    log.info(" ALL SUBSYSTEMS ONLINE — http://0.0.0.0:5000")
    log.info(" v3: HistoricalLoader + OptionChain + ORB + Swing + MLRetrain")
    log.info("="*60)


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index(): return render_template("dashboard.html")

@app.route("/api/status")
@cache.cached(timeout=5)
def api_status():
    return Response(json.dumps({
        "ready":_ready,"brain_pid":brain_proc.pid if brain_proc else None,
        "risk":risk.state,
        "geo_risk":_news_engine_ref.geo_risk if _news_engine_ref else 0,
        "hist_ready":_hist_loader_ref.is_ready() if _hist_loader_ref else False,
        "hist_symbols":len(_hist_loader_ref.symbols_loaded()) if _hist_loader_ref else 0,
        "ml_retrain":_ml_retrainer_ref.get_status() if _ml_retrainer_ref else {},
    }),mimetype="application/json")

@app.route("/api/payload")
def api_payload():
    return Response(json.dumps(_build_payload()),mimetype="application/json")

@app.route("/api/macro")
@cache.cached(timeout=15)
def api_macro():
    return Response(json.dumps(macro.get_signals()),mimetype="application/json")

@app.route("/api/news")
@cache.cached(timeout=20)
def api_news():
    return Response(json.dumps(_news_engine_ref.items(50) if _news_engine_ref else []),
                    mimetype="application/json")

@app.route("/api/risk/clear",methods=["POST"])
def api_risk_clear():
    risk.manual_clear()
    return Response(json.dumps({"ok":True}),mimetype="application/json")

@app.route("/api/signals")
def api_signals():
    with _state_lock:
        sigs=sorted(_signal_registry.values(),
            key=lambda s:(s.get("rally_tag")=="NEWS RALLY",s.get("p_intra",0.5)),reverse=True)
    return Response(json.dumps(list(sigs)),mimetype="application/json")

@app.route("/api/greeks/<symbol>")
def api_greeks(symbol):
    with _state_lock:
        sig=next((v for v in _signal_registry.values() if v.get("symbol")==symbol),{})
    return Response(json.dumps({"symbol":symbol,"delta":sig.get("delta"),
        "theta":sig.get("theta_day"),"gamma":sig.get("gamma"),
        "vega":sig.get("vega"),"bs_price":sig.get("bs_price")}),mimetype="application/json")

# ── v3 NEW routes ─────────────────────────────────────────────────────────────

@app.route("/api/option_chain")
@cache.cached(timeout=60)
def api_option_chain():
    chains=_option_chain_ref.get_all_chains() if _option_chain_ref else {}
    return Response(json.dumps(_sanitize(chains)),mimetype="application/json")

@app.route("/api/option_chain/<symbol>")
def api_option_chain_symbol(symbol):
    chain=_option_chain_ref.get_chain(symbol) if _option_chain_ref else None
    return Response(json.dumps(_sanitize(chain or {"error":"not_found"})),
                    mimetype="application/json")

@app.route("/api/swings")
@cache.cached(timeout=300)
def api_swings():
    with _state_lock: q=list(_swing_queue)
    return Response(json.dumps(_sanitize(q)),mimetype="application/json")

@app.route("/api/swings/scan",methods=["POST"])
def api_swings_scan():
    """Trigger an immediate swing scan (for manual use / testing)."""
    if _swing_ref:
        threading.Thread(target=_swing_ref.run_nightly_scan,daemon=True).start()
        return Response(json.dumps({"ok":True,"msg":"scan_triggered"}),mimetype="application/json")
    return Response(json.dumps({"ok":False}),mimetype="application/json")

@app.route("/api/orb")
@cache.cached(timeout=10)
def api_orb():
    orbs=_orb_ref.get_all_orbs() if _orb_ref else {}
    with _state_lock: alerts=list(_orb_alerts[:20])
    return Response(json.dumps(_sanitize({"orb_levels":orbs,"alerts":alerts})),
                    mimetype="application/json")

@app.route("/api/ml_retrain",methods=["POST"])
def api_ml_retrain():
    """Trigger an immediate ML retrain (for manual use / testing)."""
    if _ml_retrainer_ref:
        _ml_retrainer_ref.run_retrain()
        return Response(json.dumps({"ok":True,"msg":"retrain_started"}),mimetype="application/json")
    return Response(json.dumps({"ok":False}),mimetype="application/json")

@app.route("/api/ml_retrain/status")
def api_ml_retrain_status():
    status=_ml_retrainer_ref.get_status() if _ml_retrainer_ref else {"state":"not_init"}
    return Response(json.dumps(status),mimetype="application/json")

@app.route("/api/historical/<symbol>")
def api_historical(symbol):
    if _hist_loader_ref is None:
        return Response(json.dumps({"error":"not_init"}),mimetype="application/json")
    df=_hist_loader_ref.get_daily(symbol)
    if df is None:
        return Response(json.dumps({"error":"no_data"}),mimetype="application/json")
    # Return last 60 rows as JSON (lightweight)
    tail=df.tail(60)
    return Response(json.dumps({
        "symbol":symbol,
        "rows":len(df),
        "last":tail.to_dict(orient="records") if hasattr(tail,"to_dict") else [],
    }),mimetype="application/json")


# ── SocketIO ──────────────────────────────────────────────────────────────────
@socketio.on("connect")
def on_connect(auth=None):
    socketio.emit("full_payload",_sanitize(_build_payload()))

@socketio.on("request_full")
def on_request_full():
    socketio.emit("full_payload",_sanitize(_build_payload()))

@socketio.on("request_orb")
def on_request_orb():
    orbs=_orb_ref.get_all_orbs() if _orb_ref else {}
    socketio.emit("orb_data",_sanitize(orbs))

@socketio.on("request_swings")
def on_request_swings():
    with _state_lock: q=list(_swing_queue)
    socketio.emit("swing_data",_sanitize(q))

@socketio.on("request_option_chain")
def on_request_option_chain(data=None):
    sym=(data or {}).get("symbol","")
    if sym and _option_chain_ref:
        chain=_option_chain_ref.get_chain(sym)
        socketio.emit("option_chain_data",_sanitize({"symbol":sym,"chain":chain}))


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    threading.Thread(target=_boot,daemon=True,name="Boot").start()
    socketio.run(app,host="0.0.0.0",port=5000,
                 debug=cfg.DEBUG,use_reloader=False,log_output=False)
