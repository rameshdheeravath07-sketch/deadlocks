"""
╔══════════════════════════════════════════════════════════════════╗
║  SUPREME DESK — Flask + SocketIO Application                     ║
╚══════════════════════════════════════════════════════════════════╝
"""
import threading, time, logging
from datetime import datetime
from flask import Flask, jsonify, render_template
from flask_socketio import SocketIO
from flask_caching import Cache

from config import cfg
from dhan_engine import DhanEngine
from brain import SupremeBrain, FinBERTEngine
from exit_logic import intraday_exits, swing_exits
from macro_engine import MacroEngine
from risk_engine import RiskEngine
from news_engine import NewsEngine

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S")
logger = logging.getLogger("supreme.app")

# ── Flask / SocketIO ──────────────────────────────────────────────────
app = Flask(__name__)
app.config.update(SECRET_KEY=cfg.SECRET_KEY,
                  CACHE_TYPE="SimpleCache", CACHE_DEFAULT_TIMEOUT=20)
cache    = Cache(app)
socketio = SocketIO(app, async_mode="eventlet", cors_allowed_origins="*",
                    logger=False, engineio_logger=False)

# ── Engine instances ──────────────────────────────────────────────────
dhan    = DhanEngine(cfg.DHAN_CLIENT_ID, cfg.DHAN_ACCESS_TOKEN,
                     cfg.SECTOR_MAP, cfg.FNO_WATCHLIST)
macro   = MacroEngine(cfg.BRENT_BULLISH_MAX, cfg.USDINR_BULLISH_MAX,
                      cfg.GIFT_PREMIUM_MIN)
risk    = RiskEngine(cfg.BLACK_SWAN_SIGMA, cfg.ANOMALY_CONTAMINATION)
finbert = FinBERTEngine()
news    = NewsEngine(cfg.RSS_FEEDS, finbert, cfg.NEWSAPI_KEY)
brain   = SupremeBrain()
brain.finbert = finbert

_ready = False
_prev_prices: dict = {}


# ── Boot sequence ─────────────────────────────────────────────────────
def _boot():
    global _ready
    logger.info("SUPREME DESK BOOT…")
    dhan.start(); macro.start(); news.start()

    def _ml():
        brain.initialise()
        logger.info("Brain ready.")

    threading.Thread(target=_ml, daemon=True, name="brain-init").start()
    time.sleep(3)
    _ready = True
    logger.info("SUPREME DESK READY.")
    _broadcast_loop()

def _broadcast_loop():
    def loop():
        while True:
            try:
                socketio.emit("update", _payload())
            except Exception as e:
                logger.error("Broadcast: %s", e)
            time.sleep(2)
    threading.Thread(target=loop, daemon=True, name="broadcast").start()


# ── Payload builder ───────────────────────────────────────────────────
def _payload() -> dict:
    global _prev_prices

    fno_snaps  = dhan.fno_snapshots()
    news_score = news.avg_sentiment()

    # Risk update on live ticks
    risk_status = risk._status()
    for snap in fno_snaps:
        sid  = str(snap["security_id"])
        ltp  = snap["ltp"]
        prev = _prev_prices.get(sid, ltp)
        rs   = risk.update(snap["symbol"], ltp, prev, snap["vol"],
                            ltp*0.9997, ltp*1.0003)
        _prev_prices[sid] = ltp
        risk_status = rs

    # ML predictions
    news_scores = {str(i["security_id"]): news_score for i in cfg.FNO_WATCHLIST}
    forecasts = brain.batch(cfg.FNO_WATCHLIST, dhan, news_scores) if brain.ready                 else [{**i, "p_intra":0.5,"p_swing":0.5,"dir_intra":"NEUTRAL",
                        "dir_swing":"NEUTRAL","conf_intra":0,"conf_swing":0,
                        "model_probs":{},"news_tilt":0,
                        "ltp":dhan.snapshot(str(i["security_id"])).get("ltp",0),
                        "vol":0,"oi":0,"lot":i["lot"]} for i in cfg.FNO_WATCHLIST]

    # Exit signals + freeze BUY if risk is frozen
    intraday_signals, swing_signals = [], []
    for fc in forecasts:
        sid   = str(next((i["security_id"] for i in cfg.FNO_WATCHLIST
                          if i["symbol"]==fc["symbol"]), "0"))
        ohlcv = dhan.ohlcv(sid)
        ltp   = fc["ltp"]
        dir_i = fc["dir_intra"]
        dir_s = fc["dir_swing"]

        if risk_status["freeze_buy"]:
            dir_i = "FROZEN" if dir_i=="BULLISH" else dir_i
            dir_s = "FROZEN" if dir_s=="BULLISH" else dir_s

        macro_sigs = macro.get_signals()
        if not macro_sigs.get("macro_ok", True) and dir_i=="BULLISH":
            dir_i = "MACRO_BLOCKED"
        if not macro_sigs.get("macro_ok", True) and dir_s=="BULLISH":
            dir_s = "MACRO_BLOCKED"

        intra = intraday_exits(fc["symbol"], ltp, ohlcv, dir_i)
        swing = swing_exits(fc["symbol"], ltp, ohlcv, dir_s)
        intraday_signals.append({**fc, **intra, "dir_intra":dir_i})
        swing_signals.append({**fc, **swing, "dir_swing":dir_s})

    return {
        "ts":        datetime.now().strftime("%H:%M:%S"),
        "risk":      risk_status,
        "macro":     macro.get_signals(),
        "intraday":  intraday_signals,
        "swing":     swing_signals,
        "heatmap":   dhan.sector_heatmap(),
        "news":      news.items(30),
        "ml_ready":  brain.ready,
        "sys_ready": _ready,
        "geo_risk":  round(news.geo_risk, 3),
    }


# ── Routes ────────────────────────────────────────────────────────────
@app.route("/")
def index(): return render_template("dashboard.html")

@app.route("/api/status")
@cache.cached(timeout=5)
def api_status():
    return jsonify({"ready":_ready,"ml":brain.ready,
                    "risk":risk.state,"mode":"LIVE" if dhan._dhan else "SIM"})

@app.route("/api/macro")
@cache.cached(timeout=30)
def api_macro(): return jsonify(macro.get_signals())

@app.route("/api/intraday")
def api_intraday(): return jsonify(_payload()["intraday"])

@app.route("/api/swing")
def api_swing(): return jsonify(_payload()["swing"])

@app.route("/api/news")
@cache.cached(timeout=30)
def api_news(): return jsonify(news.items(50))

@app.route("/api/risk/clear", methods=["POST"])
def api_risk_clear(): risk.manual_clear(); return jsonify({"ok":True})

@socketio.on("connect")
def on_connect(): socketio.emit("update", _payload())

@socketio.on("request")
def on_request(): socketio.emit("update", _payload())


# ── Entry ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    threading.Thread(target=_boot, daemon=True, name="boot").start()
    socketio.run(app, host="0.0.0.0", port=5000,
                 debug=cfg.DEBUG, use_reloader=False)
