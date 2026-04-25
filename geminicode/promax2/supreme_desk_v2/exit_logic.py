"""
exit_logic.py
=============
Intraday exits : T1/T2 (theta-adjusted ATR) + Greeks
Swing exits    : 4-6 % target + 20-EMA trailing stop
"""
from datetime import datetime, date, timedelta
from typing import Optional

import numpy as np

from greeks.black_scholes import (
    greeks, atm_strike, theta_factor, theta_adj_target,
    minutes_to_close, time_to_expiry, RISK_FREE,
)


def _ohlcv_from_ring(ring) -> np.ndarray:
    snap = ring.snapshot()
    n    = len(snap)
    if n < 5:
        return np.zeros((1, 5))
    ltp = snap["ltp"].astype("f8")
    vol = snap["vol"].astype("f8")
    bar  = max(1, n // 60)
    rows = min(60, n // bar)
    out  = np.zeros((rows, 5))
    for i in range(rows):
        sl = slice(i * bar, (i + 1) * bar)
        pc = ltp[sl]
        out[i] = [pc[0], pc.max(), pc.min(), pc[-1], vol[sl].sum()]
    return out


def _atr(ohlcv: np.ndarray, p: int = 14) -> float:
    if len(ohlcv) < p + 1:
        return float(np.mean(ohlcv[-5:, 1] - ohlcv[-5:, 2])) if len(ohlcv) >= 5 else 0.0
    h, l, c = ohlcv[:, 1], ohlcv[:, 2], ohlcv[:, 3]
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return float(tr[-p:].mean())


def _ema20(c: np.ndarray) -> float:
    if len(c) < 2:
        return float(c[-1]) if len(c) else 0.0
    a = 2.0 / 21.0; v = c[0]
    for x in c[1:]: v = a * x + (1 - a) * v
    return float(v)


def _expiry_label() -> str:
    t = date.today()
    d = (3 - t.weekday()) % 7
    exp = t + timedelta(days=d if d else 7)
    return exp.strftime("%-d %b").upper()


def intraday_exits(symbol: str, ltp: float, ring,
                   direction: str, now: Optional[datetime] = None) -> dict:
    if now is None:
        now = datetime.now()
    ohlcv = _ohlcv_from_ring(ring)
    atr   = _atr(ohlcv) or ltp * 0.005
    theta = theta_factor(now)
    mins  = minutes_to_close(now)
    sign  = 1.0 if direction == "BULLISH" else -1.0

    t1_raw = ltp + sign * atr * 0.8 * theta
    t2_raw = ltp + sign * atr * 1.8 * theta
    sl     = round(ltp - sign * atr * 1.5, 2)
    rr     = round(abs(t2_raw - ltp) / (abs(sl - ltp) + 1e-9), 2)

    # Black-Scholes Greeks for the ATM option
    atm       = atm_strike(ltp, symbol)
    opt_type  = "CE" if direction == "BULLISH" else "PE"
    T         = time_to_expiry()
    iv        = 0.18   # placeholder — replace with live IV feed
    g         = greeks(ltp, atm, T, RISK_FREE, iv, opt_type)

    t1 = theta_adj_target(t1_raw, g["theta"], now)
    t2 = theta_adj_target(t2_raw, g["theta"], now)

    theta_note = (
        "FULL TARGETS ACTIVE"                          if theta >= 1.0 else
        f"THETA TIGHTENING — {mins} min left"          if theta >= 0.70 else
        f"THETA AGGRESSIVE — {mins} min left"          if theta >= 0.45 else
        f"NEAR EXPIRY SCALP ONLY — {mins} min"         if theta >= 0.05 else
        "MARKET CLOSED — NO INTRADAY SIGNALS"
    )

    exp_label = _expiry_label()
    return {
        "signal_ready":  theta > 0 and direction in ("BULLISH", "BEARISH"),
        "contract":      f"{symbol} {exp_label} {atm} {opt_type}",
        "strike":        atm,
        "opt_type":      opt_type,
        "expiry":        exp_label,
        "entry":         round(ltp, 2),
        "t1":            t1,
        "t2":            t2,
        "sl":            sl,
        "atr":           round(atr, 2),
        "theta_factor":  round(theta, 2),
        "mins_to_close": mins,
        "theta_note":    theta_note,
        "rr":            rr,
        "delta":         g["delta"],
        "theta_day":     g["theta"],
        "gamma":         g["gamma"],
        "vega":          g["vega"],
        "bs_price":      g["price"],
    }


def swing_exits(symbol: str, ltp: float, ring, direction: str) -> dict:
    ohlcv = _ohlcv_from_ring(ring)
    close = ohlcv[:, 3] if len(ohlcv) > 1 else np.array([ltp])
    ema20 = _ema20(close[-20:] if len(close) >= 20 else close)

    # FIX: For HOLD/NEUTRAL direction show BULLISH scenario targets (upside
    # potential) so the swing table is informative rather than showing
    # backwards bearish targets (TGT HIGH < TGT LOW).  Mark with is_scenario.
    active_dir = direction if direction in ("BULLISH", "BEARISH") else "BULLISH"
    sign = 1.0 if active_dir == "BULLISH" else -1.0
    is_scenario = direction not in ("BULLISH", "BEARISH")

    tgt_low  = round(ltp * (1 + sign * 0.04), 2)
    tgt_high = round(ltp * (1 + sign * 0.06), 2)
    trail    = round(
        min(ema20, ltp * 0.97) if active_dir == "BULLISH" else max(ema20, ltp * 1.03), 2)

    today = date.today(); ed = today; td = 0
    while td < 7:
        ed += timedelta(days=1)
        if ed.weekday() < 5:
            td += 1

    mlp = round(abs(ltp - trail) / (ltp + 1e-9) * 100, 2)
    pp  = round(abs(tgt_high - ltp) / (ltp + 1e-9) * 100, 2)
    return {
        "entry":        round(ltp, 2),
        "tgt_low":      tgt_low,
        "tgt_high":     tgt_high,
        "trail_stop":   trail,
        "ema20":        round(ema20, 2),
        "exit_date":    ed.strftime("%d %b %Y"),
        "hold_days":    7,
        "max_loss_pct": mlp,
        "potential_pct":pp,
        "rr_ratio":     round(pp / (mlp + 1e-9), 2),
        "is_scenario":  is_scenario,  # True = shown as scenario, not active signal
    }
