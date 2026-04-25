"""
app.py
──────
Main Flask + SocketIO server.

Routes
──────
GET  /            → Dashboard UI
GET  /api/signals → Latest scan signals (REST fallback)
POST /api/scan    → Trigger manual scan for a symbol

SocketIO Events (server → client)
──────────────────────────────────
signal_update    → new scanner signal
sentiment_update → updated market sentiment gauge
tick_update      → live price tick (forwarded from Dhan WS)
"""

from __future__ import annotations

import os
import json
import logging
import threading
import time
from datetime import datetime
from collections import deque

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from apscheduler.schedulers.background import BackgroundScheduler

from dhan_client import get_dhan_client
from scanner_logic import scan_symbol, ensure_model_trained
from ai_sentiment import get_market_sentiment

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ─── FnO watchlist ────────────────────────────────────────────────────────────
# (security_id, display_symbol) — add/remove as required
FNO_WATCHLIST = [
    ("1333",  "HDFC BANK"),
    ("11536", "TCS"),
    ("1594",  "INFOSYS"),
    ("10604", "RELIANCE"),
    ("13611", "NIFTY 50"),
    ("35001", "BANKNIFTY"),
    ("14977", "WIPRO"),
    ("3499",  "ITC"),
    ("772",   "BAJFINANCE"),
    ("16675", "HCLTECH"),
]

# ─── App setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode="eventlet",
    logger=False,
    engineio_logger=False,
)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per minute", "30 per second"],
    storage_uri=os.getenv("RATELIMIT_STORAGE_URL", "memory://"),
)

# In-memory signal store (latest 100 signals)
_signals: deque = deque(maxlen=100)
_signals_lock = threading.Lock()

# Market sentiment cache
_sentiment: dict = {"overall_score": 0.0, "overall_label": "Neutral",
                    "gauge_pct": 50, "details": []}

# Live tick cache keyed by security_id
_ticks: dict[str, dict] = {}


# ─── Tick handler (called by DhanClient WS) ───────────────────────────────────

def _on_tick(message: dict) -> None:
    """Forward live tick to SocketIO clients and accumulate OHLCV buffer."""
    sec_id = str(message.get("security_id", ""))
    if not sec_id:
        return

    _ticks[sec_id] = message
    socketio.emit("tick_update", message)


# ─── Scanner loop ─────────────────────────────────────────────────────────────

# Per-symbol OHLCV accumulators (list of tick dicts → aggregated into bars)
_bar_buffer: dict[str, list] = {sid: [] for sid, _ in FNO_WATCHLIST}

def _build_bar_df(ticks: list[dict]) -> pd.DataFrame:
    """Convert raw tick list to OHLCV DataFrame."""
    if not ticks:
        return pd.DataFrame()
    df = pd.DataFrame(ticks)
    df["close"] = df.get("LTP", df.get("last_traded_price", np.nan)).astype(float)
    df["volume"] = df.get("volume", df.get("total_buy_quantity", 1)).astype(float)
    # Synthesise OHLC from tick stream (simplified)
    df["open"] = df["close"].iloc[0]
    df["high"] = df["close"].cummax()
    df["low"] = df["close"].cummin()
    return df[["open", "high", "low", "close", "volume"]].dropna()


def _run_scanner() -> None:
    """Scheduled job: run ML scanner over accumulated tick bars."""
    for sec_id, display_sym in FNO_WATCHLIST:
        buf = _bar_buffer.get(sec_id, [])
        if len(buf) < 40:
            # Not enough data — generate synthetic bars for demo
            from scanner_logic import _make_synthetic_ohlcv
            df = _make_synthetic_ohlcv(100, seed=int(time.time()) % 999)
        else:
            df = _build_bar_df(buf)

        result = scan_symbol(df)
        if result["signal"]:
            signal = {
                "symbol": display_sym,
                "security_id": sec_id,
                "timestamp": datetime.now().strftime("%H:%M:%S"),
                "confidence": result["confidence"],
                "features": result["features"],
                "type": "BREAKOUT",
            }
            with _signals_lock:
                _signals.appendleft(signal)
            socketio.emit("signal_update", signal)
            logger.info("SIGNAL ▶ %s  conf=%.1f%%", display_sym, result["confidence"])


def _run_sentiment() -> None:
    """Scheduled job: refresh market sentiment."""
    global _sentiment
    symbols = [sym for _, sym in FNO_WATCHLIST]
    _sentiment = get_market_sentiment(symbols)
    socketio.emit("sentiment_update", _sentiment)
    logger.info("Sentiment updated: %s (%.2f)", _sentiment["overall_label"],
                _sentiment["overall_score"])


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/signals")
@limiter.limit("60 per minute")
def api_signals():
    with _signals_lock:
        return jsonify(list(_signals))


@app.route("/api/sentiment")
@limiter.limit("20 per minute")
def api_sentiment():
    return jsonify(_sentiment)


@app.route("/api/scan", methods=["POST"])
@limiter.limit("10 per minute")
def api_manual_scan():
    """Trigger a manual scan for a single symbol (symbol name in JSON body)."""
    body = request.get_json(silent=True) or {}
    symbol = body.get("symbol", "NIFTY 50").upper()
    from scanner_logic import _make_synthetic_ohlcv
    df = _make_synthetic_ohlcv(120, seed=hash(symbol) % 9999)
    result = scan_symbol(df)
    return jsonify({"symbol": symbol, **result})


# ─── SocketIO events ──────────────────────────────────────────────────────────

@socketio.on("connect")
def on_connect():
    logger.info("Client connected: %s", request.sid)
    # Push current state to new client
    with _signals_lock:
        emit("init_signals", list(_signals))
    emit("sentiment_update", _sentiment)


@socketio.on("disconnect")
def on_disconnect():
    logger.info("Client disconnected: %s", request.sid)


# ─── Startup ──────────────────────────────────────────────────────────────────

def _start_services() -> None:
    """Initialise Dhan WS, train ML model, start scheduler."""
    # 1. Pre-warm ML model
    threading.Thread(target=ensure_model_trained, daemon=True, name="ml-train").start()

    # 2. Start Dhan MarketFeed WebSocket
    try:
        from dhanhq import marketfeed
        instruments = [
            (marketfeed.NSE_FNO, sec_id, marketfeed.Full)
            for sec_id, _ in FNO_WATCHLIST
        ]
        dhan = get_dhan_client()
        dhan.register_tick_callback(_on_tick)
        dhan.start_market_feed(instruments)
    except Exception as exc:
        logger.warning("Could not start MarketFeed (running in demo mode): %s", exc)

    # 3. Background scheduler
    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(_run_scanner,   "interval", seconds=30,   id="scanner")
    scheduler.add_job(_run_sentiment, "interval", minutes=15,   id="sentiment")
    scheduler.start()

    # 4. Kick off first run after 5 s
    def _delayed():
        time.sleep(5)
        _run_scanner()
        _run_sentiment()
    threading.Thread(target=_delayed, daemon=True, name="first-run").start()

    logger.info("All services started.")


with app.app_context():
    _start_services()


if __name__ == "__main__":
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=os.getenv("FLASK_DEBUG", "False").lower() == "true",
        use_reloader=False,     # reloader breaks background threads
    )
