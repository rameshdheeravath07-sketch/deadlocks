"""
╔══════════════════════════════════════════════════════════════════╗
║  SOVEREIGN TRADING SYSTEM — Flask + SocketIO Application        ║
╚══════════════════════════════════════════════════════════════════╝
"""
import logging
import threading
import time
from datetime import datetime

from flask import Flask, jsonify, render_template
from flask_socketio import SocketIO
from flask_caching import Cache

from config import cfg
from dhan_engine import DhanEngine
from ml_engine import SovereignEnsemble
from news_engine import NewsEngine
from risk_engine import RiskEngine

# ── Logging ──────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("sovereign.app")

# ── Flask setup ───────────────────────────────────────────────────
app = Flask(__name__)
app.config["SECRET_KEY"] = cfg.SECRET_KEY
app.config["CACHE_TYPE"]            = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 30

cache    = Cache(app)
socketio = SocketIO(app, async_mode="eventlet", cors_allowed_origins="*",
                    logger=False, engineio_logger=False)

# ── Engine instances ──────────────────────────────────────────────
dhan_engine = DhanEngine(
    client_id=cfg.DHAN_CLIENT_ID,
    access_token=cfg.DHAN_ACCESS_TOKEN,
    sector_leaders=cfg.SECTOR_LEADERS,
    fno_watchlist=cfg.FNO_WATCHLIST,
)

risk_engine = RiskEngine(
    sigma_threshold=cfg.BLACK_SWAN_SIGMA,
    contamination=cfg.ANOMALY_CONTAMINATION,
)

ml_engine = SovereignEnsemble(model_cache_dir=cfg.MODEL_CACHE_DIR)

news_engine = NewsEngine(
    rss_feeds=cfg.RSS_FEEDS,
    newsapi_key=cfg.NEWSAPI_KEY,
    gnews_key=cfg.GNEWS_KEY,
)

# ── Startup flag ──────────────────────────────────────────────────
_system_ready = False
_prev_prices: dict = {}


# ══════════════════════════════════════════════════════════════════
#  STARTUP
# ══════════════════════════════════════════════════════════════════
def _boot():
    global _system_ready
    logger.info("SOVEREIGN BOOT — initialising engines…")

    # Start live feed first (non-blocking)
    dhan_engine.start_feed()
    news_engine.start()

    # ML init in background (heavy)
    def _ml_init():
        ml_engine.initialise()
        logger.info("ML Ensemble ready.")

    t = threading.Thread(target=_ml_init, daemon=True, name="ml-init")
    t.start()

    # Wait for some data before marking ready
    time.sleep(3)
    _system_ready = True
    logger.info("SOVEREIGN SYSTEM READY ✓")

    # Start broadcast loop
    _broadcast_loop()


def _broadcast_loop():
    """Push live dashboard data to all connected clients every 2 s."""
    def loop():
        while True:
            try:
                payload = _build_dashboard_payload()
                socketio.emit("dashboard_update", payload)
            except Exception as e:
                logger.error(f"Broadcast error: {e}")
            time.sleep(2)

    t = threading.Thread(target=loop, daemon=True, name="broadcast")
    t.start()


# ══════════════════════════════════════════════════════════════════
#  DASHBOARD PAYLOAD BUILDER
# ══════════════════════════════════════════════════════════════════
def _build_dashboard_payload() -> dict:
    global _prev_prices

    # ── Risk feed (iterate live FnO ticks) ───────────────────────
    risk_status = risk_engine._status()
    fno_snap    = dhan_engine.get_fno_snapshot()

    for q in fno_snap:
        sid      = q["security_id"]
        ltp      = q["ltp"]
        prev_ltp = _prev_prices.get(sid, ltp)
        rs = risk_engine.update(
            symbol=q["symbol"], ltp=ltp, prev_ltp=prev_ltp,
            volume=q["volume"], bid=ltp * 0.9998, ask=ltp * 1.0002,
        )
        _prev_prices[sid] = ltp
        risk_status = rs   # take latest state

    # ── ML Forecasts ─────────────────────────────────────────────
    if ml_engine._ready:
        forecasts = ml_engine.batch_predict(cfg.FNO_WATCHLIST, dhan_engine)
    else:
        forecasts = [{
            "symbol": i["symbol"], "direction": "NEUTRAL",
            "probability": 0.5, "confidence": 0.0,
            "ltp": dhan_engine.latest_quote.get(str(i["security_id"]), {}).get("ltp", 0),
            "volume": 0, "oi": 0,
            "model_probs": {"xgb": 0.5, "lgb": 0.5, "lstm_gru": 0.5, "transformer": 0.5},
            "weights": ml_engine.weights,
        } for i in cfg.FNO_WATCHLIST]

    # Block BUY signals if frozen
    if risk_status["freeze_buy"]:
        for f in forecasts:
            if f["direction"] == "BULLISH":
                f["direction"] = "FROZEN"

    # ── Sector Heatmap ───────────────────────────────────────────
    heatmap = dhan_engine.get_sector_heatmap()

    # ── News Scroller ────────────────────────────────────────────
    news_items = news_engine.get_scroll_items(30)
    geo_risk   = news_engine.get_geo_risk()

    return {
        "timestamp":  datetime.now().strftime("%H:%M:%S"),
        "risk":       risk_status,
        "geo_risk":   round(geo_risk, 3),
        "forecasts":  forecasts,
        "heatmap":    heatmap,
        "news":       news_items,
        "ml_ready":   ml_engine._ready,
        "sys_ready":  _system_ready,
    }


# ══════════════════════════════════════════════════════════════════
#  ROUTES
# ══════════════════════════════════════════════════════════════════
@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/status")
@cache.cached(timeout=5)
def api_status():
    return jsonify({
        "system_ready": _system_ready,
        "ml_ready":     ml_engine._ready,
        "risk_state":   risk_engine.state,
        "dhan_mode":    "LIVE" if hasattr(dhan_engine, "_dhan") and dhan_engine._dhan else "SIMULATION",
    })


@app.route("/api/heatmap")
@cache.cached(timeout=10)
def api_heatmap():
    return jsonify(dhan_engine.get_sector_heatmap())


@app.route("/api/forecasts")
def api_forecasts():
    if ml_engine._ready:
        data = ml_engine.batch_predict(cfg.FNO_WATCHLIST, dhan_engine)
    else:
        data = []
    return jsonify(data)


@app.route("/api/news")
@cache.cached(timeout=30)
def api_news():
    return jsonify(news_engine.get_scroll_items(50))


@app.route("/api/risk")
def api_risk():
    return jsonify(risk_engine._status())


@app.route("/api/risk/clear", methods=["POST"])
def api_risk_clear():
    risk_engine.manual_clear()
    return jsonify({"status": "cleared"})


# ── SocketIO events ───────────────────────────────────────────────
@socketio.on("connect")
def on_connect():
    logger.info("Client connected.")
    socketio.emit("dashboard_update", _build_dashboard_payload())


@socketio.on("request_update")
def on_request_update():
    socketio.emit("dashboard_update", _build_dashboard_payload())


# ══════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    threading.Thread(target=_boot, daemon=True, name="boot").start()
    socketio.run(app, host="0.0.0.0", port=5000, debug=cfg.DEBUG,
                 use_reloader=False)
