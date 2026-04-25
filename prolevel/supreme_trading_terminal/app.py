"""
app.py  –  Supreme Trading Terminal v3.0
==========================================
Multi-process Flask / SocketIO application.

Architecture:
  MainProcess     : Flask + SocketIO + DhanFeed thread + NewsEngine thread
  BrainProcess    : SupremeBrain (8-model ensemble) – separate Process
  Queues          : brain_in_q (ticks -> brain) / brain_out_q (signals -> flask)

Run:
    python app.py
"""
import os
import logging
import multiprocessing as mp
import threading
import time
import ujson

from flask import Flask, render_template, jsonify
from flask_socketio import SocketIO

from config import (FLASK_SECRET, SOCKETIO_PING_INT, SOCKETIO_PING_TIMEOUT,
                    SECTORS, QUEUE_MAX, GEOPOLITICAL_ALERT_THR,
                    NEWS_RALLY_THR, SEED_UNIVERSE)
from brain.supreme_brain import brain_process_main
from feeds.dhan_feed import start_feed
from feeds.news_engine import NewsEngine
from greeks.black_scholes import greeks, atm_strike, theta_adjusted_target, time_to_expiry_years
from datetime import datetime
import pytz

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
log = logging.getLogger("App")
IST = pytz.timezone("Asia/Kolkata")

# ── Flask / SocketIO ─────────────────────────────────────────────────────────
app = Flask(__name__)
app.config["SECRET_KEY"] = FLASK_SECRET

socketio = SocketIO(
    app,
    async_mode="eventlet",
    ping_interval=SOCKETIO_PING_INT,
    ping_timeout=SOCKETIO_PING_TIMEOUT,
    json=ujson,                   # high-speed JSON serialisation
    cors_allowed_origins="*",
)

# ── Shared application state (in-memory) ─────────────────────────────────────
_state_lock      = threading.Lock()
signal_registry  = {}    # symbol -> latest signal dict
sector_data      = {s: {"change_pct": 0.0, "direction": "="} for s in SECTORS}
geo_alerts       = []    # list of {headline, score, ts}
news_rallies     = {}    # symbol -> {score, headline, ts}
macro_prices     = {"BRENT_CRUDE": 0.0, "USDINR": 0.0}

# ─────────────────────────────────────────────────────────────────────────────
# BRAIN SIGNAL CONSUMER
# ─────────────────────────────────────────────────────────────────────────────

def _consume_brain_output(out_q: mp.Queue) -> None:
    """Runs in a daemon thread – drains brain_out_q and emits to clients."""
    RISK_FREE = 0.068
    EXPIRY_DATE = datetime(2025, 4, 24, tzinfo=IST)   # updated at runtime

    while True:
        try:
            sig = out_q.get(timeout=1.0)
        except Exception:
            continue

        symbol     = sig.get("symbol", "UNKNOWN")
        confidence = sig.get("confidence", 0.0)
        direction  = sig.get("direction", "HOLD")
        black_swan = sig.get("black_swan", False)

        # ── Greeks calculation ─────────────────────────────────────────────
        spot = signal_registry.get(symbol, {}).get("ltp", 0.0)
        iv   = 0.18    # placeholder – replace with live IV from option chain
        T    = time_to_expiry_years(EXPIRY_DATE)
        K    = atm_strike(spot)
        opt_type = "CE" if direction == "BUY" else "PE"

        g = greeks(spot, K, T, RISK_FREE, iv, opt_type)

        # ── Theta-adjusted targets ─────────────────────────────────────────
        if spot > 0:
            base_t1 = spot * 1.005
            base_t2 = spot * 1.010
            t1 = theta_adjusted_target(base_t1, g["theta"], opt_type)
            t2 = theta_adjusted_target(base_t2, g["theta"], opt_type)
        else:
            t1 = t2 = 0.0

        # ── NEWS RALLY check ───────────────────────────────────────────────
        rally_tag = ""
        if symbol in news_rallies:
            rally_tag = "NEWS RALLY"

        full_signal = {
            **sig,
            "ltp":        spot,
            "atm_strike": K,
            "opt_type":   opt_type,
            "delta":      g["delta"],
            "theta":      g["theta"],
            "gamma":      g["gamma"],
            "vega":       g["vega"],
            "bs_price":   g["price"],
            "target1":    t1,
            "target2":    t2,
            "sl":         round(spot * 0.995, 2),
            "rally_tag":  rally_tag,
            "ts":         time.time(),
        }

        with _state_lock:
            signal_registry[symbol] = full_signal

        # ── Sort by confidence and emit top list ───────────────────────────
        with _state_lock:
            sorted_sigs = sorted(
                [v for v in signal_registry.values() if v["direction"] != "HOLD"],
                key=lambda x: (x.get("rally_tag") == "NEWS RALLY",
                               x["confidence"]),
                reverse=True,
            )

        socketio.emit("signal_update", {
            "signal":    full_signal,
            "top_list":  sorted_sigs[:20],
            "macro":     macro_prices,
        }, namespace="/feed")

        if black_swan:
            socketio.emit("black_swan_alert",
                          {"symbol": symbol, "iso_score": sig.get("iso_score")},
                          namespace="/feed")

# ─────────────────────────────────────────────────────────────────────────────
# SECTOR PULSE UPDATER
# ─────────────────────────────────────────────────────────────────────────────

def _update_sector_pulse() -> None:
    """Computes sector change % from signal_registry every 5 s."""
    while True:
        time.sleep(5)
        with _state_lock:
            for sector, members in SECTORS.items():
                changes = []
                for sym in members:
                    if sym in signal_registry:
                        sig = signal_registry[sym]
                        ltp  = sig.get("ltp", 0.0)
                        prev = sig.get("prev_close", ltp)
                        if prev > 0:
                            changes.append((ltp - prev) / prev * 100)
                if changes:
                    avg = sum(changes) / len(changes)
                    sector_data[sector] = {
                        "change_pct": round(avg, 3),
                        "direction":  "UP" if avg >= 0 else "DOWN",
                        "members":    len(changes),
                    }
        socketio.emit("sector_pulse", sector_data, namespace="/feed")

# ─────────────────────────────────────────────────────────────────────────────
# NEWS CALLBACKS
# ─────────────────────────────────────────────────────────────────────────────

def _on_geo_alert(headline: str, score: float) -> None:
    alert = {"headline": headline, "score": round(score, 3), "ts": time.time()}
    with _state_lock:
        geo_alerts.insert(0, alert)
        if len(geo_alerts) > 50: geo_alerts.pop()
    socketio.emit("geo_alert", alert, namespace="/feed")
    log.warning("RED ALERT emitted: %.3f | %s", score, headline)


def _on_rally(symbol: str, score: float, headline: str) -> None:
    entry = {"score": round(score, 3), "headline": headline, "ts": time.time()}
    with _state_lock:
        news_rallies[symbol] = entry
    socketio.emit("news_rally", {"symbol": symbol, **entry}, namespace="/feed")

# ─────────────────────────────────────────────────────────────────────────────
# FLASK ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/signals")
def api_signals():
    with _state_lock:
        return ujson.dumps(list(signal_registry.values()))

@app.route("/api/sectors")
def api_sectors():
    with _state_lock:
        return ujson.dumps(sector_data)

@app.route("/api/geo_alerts")
def api_geo():
    with _state_lock:
        return ujson.dumps(geo_alerts[:10])

@app.route("/api/greeks/<symbol>")
def api_greeks(symbol):
    with _state_lock:
        sig = signal_registry.get(symbol, {})
    return jsonify({
        "symbol": symbol,
        "delta":  sig.get("delta"),
        "theta":  sig.get("theta"),
        "gamma":  sig.get("gamma"),
        "vega":   sig.get("vega"),
        "bs_price": sig.get("bs_price"),
    })

# ─────────────────────────────────────────────────────────────────────────────
# SOCKETIO EVENTS
# ─────────────────────────────────────────────────────────────────────────────

@socketio.on("connect", namespace="/feed")
def on_connect():
    log.info("Client connected")

@socketio.on("subscribe", namespace="/feed")
def on_subscribe(data):
    symbol = data.get("symbol", "")
    log.info("Client subscribed to %s", symbol)

# ─────────────────────────────────────────────────────────────────────────────
# STARTUP
# ─────────────────────────────────────────────────────────────────────────────

def _start_application() -> None:
    log.info("=" * 60)
    log.info(" SUPREME TRADING TERMINAL v3.0  –  Powered by DhanHQ v2.0")
    log.info("=" * 60)

    # ── Brain process ─────────────────────────────────────────────────────────
    brain_in_q  = mp.Queue(maxsize=QUEUE_MAX)
    brain_out_q = mp.Queue(maxsize=QUEUE_MAX)
    stop_evt    = mp.Event()

    brain_proc = mp.Process(
        target=brain_process_main,
        args=(brain_in_q, brain_out_q, stop_evt),
        name="SupremeBrainProcess",
        daemon=True,
    )
    brain_proc.start()
    log.info("SupremeBrain process started (PID %d)", brain_proc.pid)

    # ── Brain output consumer thread ──────────────────────────────────────────
    threading.Thread(
        target=_consume_brain_output,
        args=(brain_out_q,),
        daemon=True,
        name="BrainConsumer",
    ).start()

    # ── Sector pulse thread ────────────────────────────────────────────────────
    threading.Thread(
        target=_update_sector_pulse,
        daemon=True,
        name="SectorPulse",
    ).start()

    # ── DhanHQ v2.0 feed ──────────────────────────────────────────────────────
    start_feed(brain_in_q, socketio)

    # ── News engine ───────────────────────────────────────────────────────────
    symbols = [f"{ex}:{sid}" for sid, ex, _ in SEED_UNIVERSE]
    news_engine = NewsEngine(
        on_geo_alert=_on_geo_alert,
        on_rally=_on_rally,
        symbols=symbols,
        poll_interval=60,
    )
    news_engine.start()

    log.info("All subsystems online. Listening on http://0.0.0.0:5000")


if __name__ == "__main__":
    # Required for multiprocessing on Linux/Codespaces
    mp.set_start_method("spawn", force=True)
    _start_application()
    socketio.run(app, host="0.0.0.0", port=5000, debug=False,
                 use_reloader=False, log_output=True)
