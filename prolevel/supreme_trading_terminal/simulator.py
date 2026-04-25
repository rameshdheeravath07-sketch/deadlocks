"""
simulator.py  –  Tick simulator for testing without live DhanHQ credentials.
Injects synthetic ticks into the same multiprocessing Queue as the live feed.

Run alongside app.py:
    python simulator.py
"""
import time
import random
import multiprocessing as mp
import numpy as np
from features.feature_engine import RingBuffer, extract_features

SYMBOLS = [
    "RELIANCE", "HDFCBANK", "INFY", "TCS", "WIPRO",
    "ICICIBANK", "LT", "SBIN", "NIFTY-FUT", "BANKNIFTY-FUT"
]

BASE_PRICES = {
    "RELIANCE":      2950.0,
    "HDFCBANK":      1720.0,
    "INFY":          1490.0,
    "TCS":           3870.0,
    "WIPRO":          480.0,
    "ICICIBANK":      970.0,
    "LT":            3480.0,
    "SBIN":           780.0,
    "NIFTY-FUT":    22350.0,
    "BANKNIFTY-FUT": 48200.0,
}


def simulate(brain_in_q: mp.Queue, socketio=None) -> None:
    rings = {s: RingBuffer() for s in SYMBOLS}
    prices = dict(BASE_PRICES)
    tick = 0

    print("[SIM] Simulator started – injecting ticks every 0.5 s")
    while True:
        sym = random.choice(SYMBOLS)
        drift = random.gauss(0, 0.0008)
        prices[sym] *= (1.0 + drift)
        ltp = round(prices[sym], 2)
        vol = random.randint(100, 50_000)
        bid = round(ltp * 0.9998, 2)
        ask = round(ltp * 1.0002, 2)
        oi  = random.randint(10_000, 5_000_000)
        ts  = time.time()

        rings[sym].push(ts, ltp, vol, bid, ask, oi)
        feat = extract_features(rings[sym],
                                macro_crude=random.gauss(88.5, 0.5),
                                macro_usdinr=random.gauss(83.5, 0.1))

        if not brain_in_q.full():
            brain_in_q.put_nowait((sym, feat.tobytes()))

        tick += 1
        if tick % 50 == 0:
            print(f"[SIM] {tick} ticks sent | {sym} ltp={ltp}")
        time.sleep(0.5)


if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(__file__))
    from brain.supreme_brain import brain_process_main

    brain_in_q  = mp.Queue(maxsize=2000)
    brain_out_q = mp.Queue(maxsize=2000)
    stop_evt    = mp.Event()

    proc = mp.Process(target=brain_process_main,
                      args=(brain_in_q, brain_out_q, stop_evt),
                      daemon=True)
    proc.start()
    print(f"[SIM] Brain PID={proc.pid}")

    # Drain output queue and print signals
    import threading
    def drain():
        while True:
            try:
                sig = brain_out_q.get(timeout=2)
                if sig["direction"] != "HOLD":
                    print(f"[SIGNAL] {sig['symbol']} | {sig['direction']} | "
                          f"conf={sig['confidence']:.3f} | "
                          f"black_swan={sig['black_swan']}")
            except: pass
    threading.Thread(target=drain, daemon=True).start()

    simulate(brain_in_q)
