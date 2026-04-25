"""
feeds/dhan_feed.py
==================
DhanHQ v2.0 WebSocket feed manager.
String exchange constants: "NSE_EQ", "NSE_FNO", "MCX_FO", "CDS_FO"
Brent Crude (MCX_FO) + USD/INR (CDS_FO) subscribed natively — no yfinance.
Falls back to correlated GBM simulation when credentials are absent.
"""
import time
import threading
import logging
import random
from typing import Dict

import numpy as np

from core.ring_buffer import ring_store  # FIX: use shared singleton, not a second RingStore()

log = logging.getLogger("DhanFeed")

try:
    from dhanhq import dhanhq, marketfeed  # type: ignore
    _DHAN_SDK = True
except ImportError:
    _DHAN_SDK = False
    log.warning("dhanhq SDK not installed — SIMULATION mode.")

# Shared state — written by feed thread, read by app thread
# ring_store imported above (shared singleton from core.ring_buffer)
macro_prices: Dict[str, float] = {"CRUDEOIL": 82.0, "USDINR": 83.5}
_macro_lock  = threading.Lock()
_sim_prices: Dict[str, float]  = {}
_running     = False

_BASE_PRICES = {
    "13": 22500, "25": 48200, "2475": 2940, "11536": 3820, "10604": 1540,
    "1333": 1680, "4963": 1210, "3045": 830, "317": 6950, "1343": 1190,
    "3787": 480, "1922": 138, "11630": 3480, "10999": 10950, "3351": 1590,
    "1270": 2560, "881": 5980, "694": 1350, "500312": 267, "14977": 292,
}

_SECTOR_CORR = {
    "Bank":   ["1333", "1232", "3045", "1343", "4963", "317"],
    "IT":     ["10604", "1594", "3787", "2885"],
    "Auto":   ["10999", "13538", "15083"],
    "Pharma": ["3351", "881", "694"],
    "Energy": ["2475", "11351", "500312", "14977"],
}


def _sid_sector(sid: str) -> str:
    for s, ids in _SECTOR_CORR.items():
        if sid in ids:
            return s
    return "Other"


def _on_tick(tick: dict) -> None:
    """Hot-path tick handler. Zero allocation. Called for every WebSocket message."""
    sid = str(tick.get("security_id", ""))
    sym = tick.get("symbol", sid)
    ltp = float(tick.get("LTP", 0))
    vol = float(tick.get("volume", 0))
    bid = float(tick.get("best_bid_price", ltp))
    ask = float(tick.get("best_ask_price", ltp))
    oi  = float(tick.get("OI", 0))
    ts  = time.time()

    # Macro instruments — update shared dict only
    if sid in ("CRUDE_OIL", "CRUDEOIL") or sym in ("CRUDEOIL",):
        with _macro_lock:
            macro_prices["CRUDEOIL"] = ltp
        return
    if sid == "USDINR" or sym == "USDINR":
        with _macro_lock:
            macro_prices["USDINR"] = ltp
        return

    ring = ring_store.get_or_create(sym or sid)
    ring.push(ts, ltp, vol, bid, ask, oi)


def _seed_sim(watchlist: list, sector_map: dict) -> None:
    for item in watchlist:
        sid = str(item["security_id"])
        _sim_prices.setdefault(sid, _BASE_PRICES.get(sid, random.uniform(100, 3000)))
    for ids in sector_map.values():
        for sid in ids:
            _sim_prices.setdefault(sid, _BASE_PRICES.get(sid, random.uniform(100, 3000)))


def _sim_loop(watchlist: list, sector_map: dict) -> None:
    _seed_sim(watchlist, sector_map)
    sym_map = {str(i["security_id"]): i["symbol"] for i in watchlist}

    while _running:
        shock = {s: np.random.normal(0, 0.0004) for s in _SECTOR_CORR}
        for sid in list(_sim_prices):
            sc  = _sid_sector(sid)
            drft = np.random.normal(shock.get(sc, 0), 0.0009)
            _sim_prices[sid] = max(_sim_prices[sid] * (1 + drft), 1.0)
            ltp = round(_sim_prices[sid], 2)
            sym = sym_map.get(sid, sid)
            ring = ring_store.get_or_create(sym)
            ring.push(time.time(), ltp,
                      random.randint(200, 80000),
                      round(ltp * 0.9997, 2),
                      round(ltp * 1.0003, 2),
                      random.randint(1000, 500_000))

        with _macro_lock:
            macro_prices["CRUDEOIL"] = round(
                macro_prices["CRUDEOIL"] * (1 + np.random.normal(0, 0.003)), 2)
            macro_prices["USDINR"] = round(
                macro_prices["USDINR"] * (1 + np.random.normal(0, 0.0001)), 4)
        time.sleep(0.4)


def start(client_id: str, access_token: str,
          watchlist: list, sector_map: dict,
          macro_instruments: list) -> None:
    global _running
    _running = True

    if _DHAN_SDK and client_id and access_token:
        _FULL = 2  # FIX: marketfeed.Full removed in recent SDK; use integer 2 for Full subscription mode
        instruments = []
        for item in watchlist:
            instruments.append((item["exchange"], str(item["security_id"]), _FULL))
        for ids in sector_map.values():
            for sid in ids:
                instruments.append(("NSE_EQ", sid, _FULL))
        for m in macro_instruments:
            instruments.append((m["exchange"], str(m["security_id"]), _FULL))

        def _live():
            try:
                # FIX: on_ticks is NOT a valid constructor kwarg in dhanhq 2.0.2.
                # Instantiate without it, then assign the callback as an attribute.
                feed = marketfeed.DhanFeed(
                    client_id=client_id,
                    access_token=access_token,
                    instruments=instruments,
                    version="v2")           # DhanHQ v2.0 mandatory
                feed.on_ticks = _on_tick   # FIX: attribute assignment, not kwarg
                feed.run_forever()
            except Exception as e:
                log.error("LiveFeed error: %s — switching to SIM", e)
                _sim_loop(watchlist, sector_map)

        threading.Thread(target=_live, daemon=True, name="DhanFeed").start()
        log.info("DhanFeed LIVE started (NSE_EQ/NSE_FNO/MCX_FO/CDS_FO).")
    else:
        threading.Thread(target=_sim_loop, args=(watchlist, sector_map),
                         daemon=True, name="SimFeed").start()
        log.info("DhanFeed SIM started.")


def get_macro() -> dict:
    with _macro_lock:
        return dict(macro_prices)
