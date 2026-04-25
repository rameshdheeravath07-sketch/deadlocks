"""
feeds/dhan_feed.py
==================
DhanHQ v2.0 WebSocket feed manager.
Uses string exchange constants: "NSE_EQ", "NSE_FNO", "MCX_FO", "CDS_FO".
Pushes feature vectors to the SupremeBrain Queue.
"""
import time
import logging
import threading
import multiprocessing as mp

import numpy as np

from config import (DHAN_CLIENT_ID, DHAN_ACCESS_TOKEN,
                    SEED_UNIVERSE, N_FEATURES, QUEUE_MAX)
from features.feature_engine import RingBuffer, extract_features

log = logging.getLogger("DhanFeed")

# Per-symbol ring buffers
_rings: dict[str, RingBuffer] = {}
_macro = {"crude": 0.0, "usdinr": 0.0}
_lock  = threading.Lock()

# Macro security_ids
_CRUDE_ID  = "CRUDE_OIL"
_USDINR_ID = "USDINR"


def _on_tick(tick: dict,
             brain_in: mp.Queue,
             socketio,
             sid_to_symbol: dict) -> None:
    """
    Called for every v2.0 tick packet.
    Zero DataFrame usage – pure NumPy hot path.
    """
    sid    = str(tick.get("security_id", ""))
    symbol = sid_to_symbol.get(sid, sid)
    ltp    = float(tick.get("LTP",  0.0))
    vol    = float(tick.get("volume", 0.0))
    bid    = float(tick.get("best_bid_price", ltp))
    ask    = float(tick.get("best_ask_price", ltp))
    oi     = float(tick.get("open_interest",  0.0))
    ts     = time.time()

    # ── Macro update ─────────────────────────────────────────────────────────
    if sid == _CRUDE_ID:
        with _lock: _macro["crude"] = ltp
        socketio.emit("macro_tick",
                      {"symbol": "BRENT_CRUDE", "ltp": ltp},
                      namespace="/feed")
        return
    if sid == _USDINR_ID:
        with _lock: _macro["usdinr"] = ltp
        socketio.emit("macro_tick",
                      {"symbol": "USDINR", "ltp": ltp},
                      namespace="/feed")
        return

    # ── Ring buffer update ───────────────────────────────────────────────────
    with _lock:
        if symbol not in _rings:
            _rings[symbol] = RingBuffer()
        ring = _rings[symbol]
        ring.push(ts, ltp, vol, bid, ask, oi)
        crude   = _macro["crude"]
        usdinr  = _macro["usdinr"]

    # ── Feature extraction (NumPy only) ──────────────────────────────────────
    feat = extract_features(ring, crude, usdinr)

    # ── Emit live tick to UI ──────────────────────────────────────────────────
    socketio.emit("live_tick",
                  {"symbol": symbol, "ltp": ltp, "vol": vol,
                   "bid": bid, "ask": ask, "oi": oi},
                  namespace="/feed")

    # ── Send to brain (non-blocking) ─────────────────────────────────────────
    if not brain_in.full():
        brain_in.put_nowait((symbol, feat.tobytes()))


def start_feed(brain_in: mp.Queue, socketio) -> None:
    """
    Launches DhanHQ v2.0 WebSocket in a background thread.
    """
    try:
        from dhanhq import marketfeed
    except ImportError:
        log.error("dhanhq not installed – run: pip install dhanhq")
        return

    # Build subscription list: [(security_id, exchange_segment, sub_type)]
    subscriptions = []
    sid_to_symbol: dict[str, str] = {}

    for (sec_id, exchange, inst) in SEED_UNIVERSE:
        subscriptions.append((sec_id, exchange,
                               marketfeed.Ticker))  # Ticker = quote+depth
        sid_to_symbol[str(sec_id)] = f"{exchange}:{sec_id}"

    def _feed_thread():
        log.info("Connecting DhanHQ v2.0 feed…")
        feed = marketfeed.DhanFeed(
            client_id    = DHAN_CLIENT_ID,
            access_token = DHAN_ACCESS_TOKEN,
            instruments  = subscriptions,
            version      = "v2",             # CRITICAL: v2 string constant
            on_ticks     = lambda t: _on_tick(t, brain_in, socketio,
                                              sid_to_symbol),
        )
        feed.run_forever()

    t = threading.Thread(target=_feed_thread, daemon=True, name="DhanFeedThread")
    t.start()
    log.info("DhanFeed thread started.")
