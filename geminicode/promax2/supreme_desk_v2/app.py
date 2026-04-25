"""
app.py — Supreme Desk v2.0
===========================
Critical Architecture:
  MainProcess    : Flask + SocketIO (never blocks on ML)
  BrainProcess   : 8-model ensemble in SEPARATE OS process (no GIL, no timeout)
  PriorityScheduler: 3-tier inference (T1/T2/T3) solves 200+ stock lag
  SocketIO push  : DELTA-ONLY — only changed signals sent, not full 200-stock list
  ujson          : 3-5x faster JSON serialisation
"""
import os
import sys
import time
import threading
import logging
import multiprocessing as mp

import json as _std_json  # FIX: standard json for SocketIO — ujson is too strict for Python True/False
import ujson as json       # ujson kept for Flask Response serialisation (3-5x faster)
from flask import Flask, render_template, Response
from flask_socketio import SocketIO
from flask_caching import Cache
import numpy as np

from config import cfg
from core.ring_buffer import ring_store as RS
from core.feature_engine import featurize, build_seq
from core.scheduler import PriorityScheduler
from brain.supreme_brain import brain_process_main
from feeds import dhan_feed, news_engine as news_mod, macro_engine, risk_engine
from feeds.fno_monitor import FnOMonitor
from exit_logic import intraday_exits, swing_exits

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S")
log = logging.getLogger("App")


def _sanitize(obj):
    """Recursively convert numpy scalars to native Python types so that
    SocketIO / standard json never raises TypeError on bool_ / int64 / float64.
    Called only on the full_payload path — not the hot delta path."""
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj) if not np.isnan(obj) else 0.0
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj

# ── Flask / SocketIO ──────────────────────────────────────────────────────────
app = Flask(__name__)
app.config.update(
    SECRET_KEY=cfg.SECRET_KEY,
    CACHE_TYPE="SimpleCache",
    CACHE_DEFAULT_TIMEOUT=10)
cache    = Cache(app)
# FIX: Do NOT pass json=ujson to SocketIO.  ujson raises TypeError on Python
# True/False (e.g. macro_ok=True) during high-speed refresh.  SocketIO uses
# standard json by default which handles booleans correctly.
socketio = SocketIO(app, async_mode="eventlet", cors_allowed_origins="*",
                    logger=False, engineio_logger=False)

# ── Shared state ─────────────────────────────────────────────────────────────
_signal_registry: dict  = {}   # sid -> full signal dict
_prev_prices:     dict  = {}   # sid -> last ltp
_sector_cache:    list  = []
_geo_alerts:      list  = []
_rally_stocks:    dict  = {}
_state_lock       = threading.RLock()
_ready            = False
_news_engine_ref  = None

# ── IPC queues — FIX: use spawn context so SemLock objects are spawn-safe ─────
# Using mp.Queue/mp.Event directly on Linux defaults to "fork" context, which
# causes "RuntimeError: SemLock created in fork context..." when the child
# process is started with spawn. Creating everything from the spawn context
# fixes this without needing mp.set_start_method() at module level.
_mp_ctx     = mp.get_context("spawn")
brain_in_q  = _mp_ctx.Queue(maxsize=cfg.QUEUE_MAXSIZE)
brain_out_q = _mp_ctx.Queue(maxsize=cfg.QUEUE_MAXSIZE)
brain_stop  = _mp_ctx.Event()
brain_proc  = None

macro  = macro_engine.MacroEngine(
    cfg.BRENT_BULLISH_MAX, cfg.USDINR_BULLISH_MAX, cfg.GIFT_PREMIUM_MIN)
risk   = risk_engine.RiskEngine(
    cfg.BLACK_SWAN_SIGMA, cfg.ANOMALY_CONTAMINATION)


# ── Geo Alert + News Rally callbacks ─────────────────────────────────────────
def _on_geo_alert(headline: str, score: float) -> None:
    alert = {
        "headline": headline,
        "score":    round(score, 3),
        "ts":       time.strftime("%H:%M:%S"),
    }
    with _state_lock:
        _geo_alerts.insert(0, alert)
        if len(_geo_alerts) > 50:
            _geo_alerts.pop()
    socketio.emit("geo_alert", alert)
    log.warning("GEO RED ALERT score=%.3f: %s", score, headline)


def _on_fno_rally(alert: dict) -> None:
    """Callback fired by FnOMonitor when a F&O stock surges >= RALLY_PCT% in 5 min."""
    socketio.emit("fno_rally", _sanitize(alert))
    log.info("FnO RALLY: %s %+.2f%%", alert.get("symbol"), alert.get("pct_chg"))


def _on_fno_selloff(alert: dict) -> None:
    """Callback fired by FnOMonitor when a F&O stock drops <= -RALLY_PCT% in 5 min."""
    socketio.emit("fno_selloff", _sanitize(alert))
    log.warning("FnO SELLOFF: %s %+.2f%%", alert.get("symbol"), alert.get("pct_chg"))


def _on_rally(symbol: str, score: float, headline: str) -> None:
    info = {"score": round(score, 3), "headline": headline, "ts": time.strftime("%H:%M")}
    with _state_lock:
        _rally_stocks[symbol] = info
    socketio.emit("news_rally", {"symbol": symbol, **info})
    log.info("NEWS RALLY: %s score=%.3f", symbol, score)


# ── Brain output consumer ─────────────────────────────────────────────────────
def _consume_brain() -> None:
    while True:
        try:
            result = brain_out_q.get(timeout=1.0)
        except Exception:
            continue
        if result is None:
            break

        sym    = result.get("symbol", "")
        sid    = result.get("security_id", "")
        conf   = result.get("confidence", 0.5)
        dirn   = result.get("direction", "NEUTRAL")
        b_swan = result.get("black_swan", False)
        iso    = result.get("iso_score", 0.0)

        # Resolve LTP from ring store
        ring = RS.get_or_create(sym) if sym else None
        ltp  = float(ring.latest["ltp"]) if ring and ring.n > 0 else 0.0

        # Update risk engine
        prev = _prev_prices.get(sid, ltp)
        risk.update(sym, ltp, prev, 10000, ltp * 0.9997, ltp * 1.0003)
        _prev_prices[sid] = ltp

        # Apply macro / risk gates
        macro_sigs = macro.get_signals()
        if not macro_sigs.get("macro_ok", True) and dirn == "BULLISH":
            dirn = "MACRO_BLOCKED"
        risk_stat = risk._status()
        if risk_stat["freeze_buy"] and dirn == "BULLISH":
            dirn = "FROZEN"

        # Exit calculations (runs on app process, not brain)
        intra = intraday_exits(sym, ltp, ring, dirn) if ring else {}
        swing = swing_exits(sym, ltp, ring, dirn)    if ring else {}

        # News rally tag
        rally_tag = ""
        with _state_lock:
            if sym in _rally_stocks:
                rally_tag = "NEWS RALLY"

        full = {
            "symbol":      sym,
            "security_id": sid,
            "ltp":         ltp,
            "direction":   dirn,
            "p_intra":     round(conf, 4),
            "conf_intra":  round(abs(conf - 0.5) * 2, 4),
            "model_votes": result.get("model_votes", {}),
            "black_swan":  b_swan,
            "iso_score":   round(iso, 4),
            "rally_tag":   rally_tag,
            **intra,
            "swing":       swing,
            "ts":          time.time(),
        }
        with _state_lock:
            _signal_registry[sid] = full

        # DELTA push — only this one signal, not all 200+
        socketio.emit("signal_delta", full)

        if b_swan:
            socketio.emit("black_swan", {"symbol": sym, "iso_score": iso})

        # Update macro from DhanFeed native prices
        mp_vals = dhan_feed.get_macro()
        macro.update_brent(mp_vals.get("CRUDEOIL", 82.0))
        macro.update_usdinr(mp_vals.get("USDINR", 83.5))


# ── Sector pulse (5 s loop) ───────────────────────────────────────────────────
def _sector_pulse_loop() -> None:
    global _sector_cache
    while True:
        time.sleep(5)
        rows = []
        for sector, sids in cfg.SECTOR_MAP.items():
            changes = []
            for sid in sids:
                if sid not in RS:
                    continue
                ring = RS.get_or_create(sid)
                if ring.n < 2:
                    continue
                snap = ring.snapshot()
                if len(snap) < 2:
                    continue
                ltps = snap["ltp"]
                chg  = (float(ltps[-1]) - float(ltps[0])) / (float(ltps[0]) + 1e-9) * 100
                changes.append(chg)
            avg = float(np.mean(changes)) if changes else 0.0
            rows.append({
                "sector":     sector,
                "change_pct": round(avg, 3),
                "direction":  "UP" if avg >= 0 else "DOWN",
                "members":    len(changes),
            })
        rows.sort(key=lambda r: r["change_pct"], reverse=True)
        with _state_lock:
            _sector_cache = rows
        socketio.emit("sector_pulse", rows)


# ── Scheduler submit function ─────────────────────────────────────────────────
def _submit_to_brain(symbol: str, security_id: str) -> None:
    ring = RS.get_or_create(symbol)
    if ring.n < 5:
        return
    feat  = featurize(
        ring,
        macro_crude  = dhan_feed.macro_prices.get("CRUDEOIL", 82.0),
        macro_usdinr = dhan_feed.macro_prices.get("USDINR", 83.5))
    seq   = build_seq(ring)
    snap  = ring.snapshot()
    close = snap["ltp"].astype(np.float32)
    ns    = _news_engine_ref.avg_sentiment() if _news_engine_ref else 0.0

    if not brain_in_q.full():
        brain_in_q.put_nowait(
            (symbol, security_id,
             feat.tobytes(),
             seq.tobytes(),
             close.tobytes(),
             ns))


def _score_fn(sid: str) -> float:
    if sid not in RS:
        return 0.0
    ring = RS.get_or_create(sid)
    if ring.n < 1:
        return 0.0
    lt = ring.latest
    return float(lt["vol"]) * float(lt["oi"] + 1)


# ── Full payload builder ──────────────────────────────────────────────────────
def _build_payload() -> dict:
    with _state_lock:
        sigs = list(_signal_registry.values())
    sigs.sort(
        key=lambda s: (s.get("rally_tag") == "NEWS RALLY", s.get("p_intra", 0.5)),
        reverse=True)
    return {
        "ts":           time.strftime("%H:%M:%S"),
        "risk":         risk._status(),
        "macro":        macro.get_signals(),
        "signals":      sigs[:100],
        "sector_pulse": _sector_cache,
        "news":         _news_engine_ref.items(30) if _news_engine_ref else [],
        "geo_alerts":   _geo_alerts[:10],
        "rally_stocks": _rally_stocks,
        "ml_ready":     True,
        "sys_ready":    _ready,
        "geo_risk":     round(_news_engine_ref.geo_risk, 3) if _news_engine_ref else 0.0,
    }


# ── Boot ──────────────────────────────────────────────────────────────────────
def _boot() -> None:
    global _news_engine_ref, brain_proc, _ready

    log.info("=" * 60)
    log.info(" SUPREME DESK v2.0 BOOT")
    log.info("=" * 60)

    # 1. BrainProcess — separate OS process (eliminates TimeoutErrors)
    # FIX: use _mp_ctx.Process (spawn context) to match the Queue/Event context
    brain_proc = _mp_ctx.Process(
        target=brain_process_main,
        args=(brain_in_q, brain_out_q, brain_stop, cfg.BRAIN_WORKERS),
        name="SupremeBrainProcess",
        daemon=True)
    brain_proc.start()
    log.info("BrainProcess PID=%d", brain_proc.pid)

    # 2. Brain output consumer thread
    threading.Thread(target=_consume_brain, daemon=True, name="BrainConsumer").start()

    # 3. DhanHQ v2.0 feed
    dhan_feed.start(
        cfg.DHAN_CLIENT_ID, cfg.DHAN_ACCESS_TOKEN,
        cfg.FNO_WATCHLIST, cfg.SECTOR_MAP, cfg.MACRO_INSTRUMENTS)

    # 4. Macro engine
    macro.start()

    # 5. News engine with FinBERT + callbacks
    _news_engine_ref = news_mod.NewsEngine(
        feeds         = cfg.RSS_FEEDS,
        newsapi_key   = cfg.NEWSAPI_KEY,
        geo_alert_thr = cfg.GEO_ALERT_THR,
        rally_thr     = cfg.NEWS_RALLY_THR,
        on_geo_alert  = _on_geo_alert,
        on_rally      = _on_rally)
    _news_engine_ref.start()

    # 6. Sector pulse thread
    threading.Thread(
        target=_sector_pulse_loop, daemon=True, name="SectorPulse").start()

    # 7. F&O price-based rally monitor (24/7, works in sim mode too)
    fno_mon = FnOMonitor(
        watchlist  = cfg.FNO_WATCHLIST,
        ring_store = RS,
        on_rally   = _on_fno_rally,
        on_selloff = _on_fno_selloff)
    fno_mon.start()

    # 8. Priority scheduler (3-tier — THE fix for 200+ stock lag)
    scheduler = PriorityScheduler(
        watchlist     = cfg.FNO_WATCHLIST,
        submit_fn     = _submit_to_brain,
        tier1_size    = cfg.TIER1_SIZE,
        tier2_size    = cfg.TIER2_SIZE,
        tier3_interval= cfg.TIER3_INTERVAL,
        score_fn      = _score_fn)
    scheduler.start()

    _ready = True
    log.info("All subsystems online. http://0.0.0.0:5000")


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/status")
@cache.cached(timeout=5)
def api_status():
    return Response(
        json.dumps({
            "ready":     _ready,
            "brain_pid": brain_proc.pid if brain_proc else None,
            "risk":      risk.state,
            "geo_risk":  _news_engine_ref.geo_risk if _news_engine_ref else 0,
        }),
        mimetype="application/json")


@app.route("/api/payload")
def api_payload():
    return Response(json.dumps(_build_payload()), mimetype="application/json")


@app.route("/api/macro")
@cache.cached(timeout=15)
def api_macro():
    return Response(json.dumps(macro.get_signals()), mimetype="application/json")


@app.route("/api/news")
@cache.cached(timeout=20)
def api_news():
    return Response(
        json.dumps(_news_engine_ref.items(50) if _news_engine_ref else []),
        mimetype="application/json")


@app.route("/api/risk/clear", methods=["POST"])
def api_risk_clear():
    risk.manual_clear()
    return Response(json.dumps({"ok": True}), mimetype="application/json")


@app.route("/api/signals")
def api_signals():
    with _state_lock:
        sigs = sorted(
            _signal_registry.values(),
            key=lambda s: (s.get("rally_tag") == "NEWS RALLY", s.get("p_intra", 0.5)),
            reverse=True)
    return Response(json.dumps(list(sigs)), mimetype="application/json")


@app.route("/api/greeks/<symbol>")
def api_greeks(symbol: str):
    with _state_lock:
        sig = next(
            (v for v in _signal_registry.values() if v.get("symbol") == symbol), {})
    return Response(
        json.dumps({
            "symbol":   symbol,
            "delta":    sig.get("delta"),
            "theta":    sig.get("theta_day"),
            "gamma":    sig.get("gamma"),
            "vega":     sig.get("vega"),
            "bs_price": sig.get("bs_price"),
        }),
        mimetype="application/json")


# ── SocketIO ──────────────────────────────────────────────────────────────────
@socketio.on("connect")
def on_connect(auth=None):  # FIX: accept mandatory auth kwarg — omitting it rejects reconnects on page refresh
    socketio.emit("full_payload", _sanitize(_build_payload()))


@socketio.on("request_full")
def on_request_full():
    socketio.emit("full_payload", _sanitize(_build_payload()))


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # FIX: mp.set_start_method("spawn") removed — _mp_ctx = mp.get_context("spawn")
    # at module level already ensures all Queue/Event/Process objects use the
    # spawn context.  Calling set_start_method here would be too late (queues
    # already created) and raises RuntimeError on some platforms.
    threading.Thread(target=_boot, daemon=True, name="Boot").start()
    socketio.run(
        app, host="0.0.0.0", port=5000,
        debug=cfg.DEBUG, use_reloader=False, log_output=False)
