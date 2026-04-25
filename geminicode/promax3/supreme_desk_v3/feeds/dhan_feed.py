"""feeds/dhan_feed.py — DhanHQ v2.0 WebSocket feed (unchanged from v2)."""
import random
import threading
import time
import logging
from typing import Dict

import numpy as np
from core.ring_buffer import ring_store

log=logging.getLogger("DhanFeed")

try:
    from dhanhq import dhanhq,marketfeed
    _DHAN_SDK=True
except ImportError:
    _DHAN_SDK=False
    log.warning("dhanhq SDK not installed — SIMULATION mode.")

macro_prices: Dict[str,float]={"CRUDEOIL":82.0,"USDINR":83.5}
_macro_lock=threading.Lock()
_sim_prices: Dict[str,float]={}
_running=False

_BASE_PRICES={
    "13":22500,"25":48200,"2475":2940,"11536":3820,"10604":1540,
    "1333":1680,"4963":1210,"3045":830,"317":6950,"1343":1190,
    "3787":480,"1922":138,"11630":3480,"10999":10950,"3351":1590,
    "1270":2560,"881":5980,"694":1350,"500312":267,"14977":292,
}

_SECTOR_CORR={
    "Bank":["1333","1232","3045","1343","4963","317"],
    "IT":["10604","1594","3787","2885"],
    "Auto":["10999","13538","15083"],
    "Pharma":["3351","881","694"],
    "Energy":["2475","11351","500312","14977"],
}

def _sid_sector(sid):
    for s,ids in _SECTOR_CORR.items():
        if sid in ids: return s
    return "Other"

def _on_tick(tick):
    sid=str(tick.get("security_id",""))
    sym=tick.get("symbol",sid)
    ltp=float(tick.get("LTP",0)); vol=float(tick.get("volume",0))
    bid=float(tick.get("best_bid_price",ltp)); ask=float(tick.get("best_ask_price",ltp))
    oi=float(tick.get("OI",0)); ts=time.time()
    if sid in ("CRUDE_OIL","CRUDEOIL") or sym in ("CRUDEOIL",):
        with _macro_lock: macro_prices["CRUDEOIL"]=ltp; return
    if sid=="USDINR" or sym=="USDINR":
        with _macro_lock: macro_prices["USDINR"]=ltp; return
    ring=ring_store.get_or_create(sym or sid)
    ring.push(ts,ltp,vol,bid,ask,oi)

def _seed_sim(watchlist,sector_map):
    for item in watchlist:
        sid=str(item["security_id"])
        _sim_prices.setdefault(sid,_BASE_PRICES.get(sid,random.uniform(100,3000)))
    for ids in sector_map.values():
        for sid in ids:
            _sim_prices.setdefault(sid,_BASE_PRICES.get(sid,random.uniform(100,3000)))

def _sim_loop(watchlist,sector_map):
    _seed_sim(watchlist,sector_map)
    sym_map={str(i["security_id"]):i["symbol"] for i in watchlist}
    while _running:
        shock={s:np.random.normal(0,0.0004) for s in _SECTOR_CORR}
        for sid in list(_sim_prices):
            sc=_sid_sector(sid); drft=np.random.normal(shock.get(sc,0),0.0009)
            _sim_prices[sid]=max(_sim_prices[sid]*(1+drft),1.0)
            ltp=round(_sim_prices[sid],2); sym=sym_map.get(sid,sid)
            ring=ring_store.get_or_create(sym)
            ring.push(time.time(),ltp,random.randint(200,80000),
                      round(ltp*0.9997,2),round(ltp*1.0003,2),random.randint(1000,500_000))
        with _macro_lock:
            macro_prices["CRUDEOIL"]=round(macro_prices["CRUDEOIL"]*(1+np.random.normal(0,0.003)),2)
            macro_prices["USDINR"]=round(macro_prices["USDINR"]*(1+np.random.normal(0,0.0001)),4)
        time.sleep(0.4)

def start(client_id,access_token,watchlist,sector_map,macro_instruments):
    global _running; _running=True
    if _DHAN_SDK and client_id and access_token:
        _FULL=2; instruments=[]
        for item in watchlist:
            instruments.append((item["exchange"],str(item["security_id"]),_FULL))
        for ids in sector_map.values():
            for sid in ids: instruments.append(("NSE_EQ",sid,_FULL))
        for m in macro_instruments:
            instruments.append((m["exchange"],str(m["security_id"]),_FULL))
        def _live():
            import asyncio
            try:
                # Create and set a new event loop for this background thread
                asyncio.set_event_loop(asyncio.new_event_loop())
                
                feed=marketfeed.DhanFeed(client_id=client_id,access_token=access_token,
                    instruments=instruments,version="v2")
                feed.on_ticks=_on_tick; feed.run_forever()
            except Exception as e:
                log.error("LiveFeed error: %s — switching to SIM",e)
                _sim_loop(watchlist,sector_map)
        threading.Thread(target=_live,daemon=True,name="DhanFeed").start()
        log.info("DhanFeed LIVE started.")
    else:
        threading.Thread(target=_sim_loop,args=(watchlist,sector_map),
                         daemon=True,name="SimFeed").start()
        log.info("DhanFeed SIM started.")

def get_macro():
    with _macro_lock: return dict(macro_prices)
