"""
╔══════════════════════════════════════════════════════════════╗
║  EXIT & TARGET ENGINE                                        ║
║  Intraday: T1/T2 + Theta-Decay Logic + ATR Hard SL          ║
║  Swing: 4-6% 8-Day Target + 20-EMA Trailing Stop            ║
╚══════════════════════════════════════════════════════════════╝
"""
import math
from datetime import datetime, date, timedelta
from typing import Optional
import numpy as np


# ══════════════════════════════════════════════════════════════════════
#  ATR (Average True Range) — pure NumPy
# ══════════════════════════════════════════════════════════════════════

def calc_atr(ohlcv: np.ndarray, period: int = 14) -> float:
    """Pure-NumPy ATR. ohlcv shape (n, 5). Returns float."""
    if len(ohlcv) < period + 1:
        if len(ohlcv) > 1:
            # Fallback: range-based estimate
            return float(np.mean(ohlcv[-5:, 1] - ohlcv[-5:, 2]))
        return 0.0
    h, l, c = ohlcv[:, 1], ohlcv[:, 2], ohlcv[:, 3]
    prev_c  = np.roll(c, 1); prev_c[0] = c[0]
    tr = np.maximum(h - l, np.maximum(abs(h - prev_c), abs(l - prev_c)))
    return float(np.mean(tr[-period:]))


def calc_ema20(close_arr: np.ndarray) -> float:
    """20-bar EMA of close prices."""
    if len(close_arr) < 2: return float(close_arr[-1]) if len(close_arr) else 0.0
    alpha = 2.0 / 21.0
    val   = close_arr[0]
    for x in close_arr[1:]:
        val = alpha * x + (1 - alpha) * val
    return float(val)


# ══════════════════════════════════════════════════════════════════════
#  THETA DECAY FACTOR
# ══════════════════════════════════════════════════════════════════════

def theta_decay_factor(now: Optional[datetime] = None) -> float:
    """
    Returns a multiplier in (0, 1] that tightens T1/T2 as expiry nears.
    - Before 2:30 PM  → 1.0  (full targets)
    - 2:30–3:00 PM    → 0.70 (moderate tighten)
    - 3:00–3:20 PM    → 0.45 (aggressive tighten)
    - 3:20–3:30 PM    → 0.20 (near-expiry scalp only)
    - After 3:30 PM   → 0.00 (no new intraday signals)
    """
    if now is None: now = datetime.now()
    h, m = now.hour, now.minute
    mins_since_open = (h - 9) * 60 + m - 15   # 9:15 = 0 min

    # Outside market hours → no factor needed
    if h < 9 or (h == 9 and m < 15):  return 1.0
    if h > 15 or (h == 15 and m >= 30): return 0.0

    total_mins = (15 - 9) * 60 + 30 - 15   # 375 min total session
    elapsed    = (h - 9) * 60 + m - 15
    remaining  = total_mins - elapsed

    # Theta knee: starts biting hard in last 90 min
    if remaining > 90:  return 1.0
    if remaining > 60:  return 0.70
    if remaining > 30:  return 0.45
    if remaining > 10:  return 0.20
    return 0.05


def minutes_to_close(now: Optional[datetime] = None) -> int:
    if now is None: now = datetime.now()
    close_time = now.replace(hour=15, minute=30, second=0, microsecond=0)
    delta = (close_time - now).total_seconds()
    return max(0, int(delta / 60))


# ══════════════════════════════════════════════════════════════════════
#  ATM OPTION STRIKE CALCULATOR
# ══════════════════════════════════════════════════════════════════════

_STRIKE_STEPS = {
    "NIFTY":     50,
    "BANKNIFTY": 100,
    "FINNIFTY":  50,
    "_DEFAULT":  5,    # individual stocks
}

def _expiry_label() -> str:
    """Returns next weekly expiry date string e.g. '28 APR'"""
    today = date.today()
    # Next Thursday (weekday=3)
    days_ahead = (3 - today.weekday()) % 7
    if days_ahead == 0: days_ahead = 7
    exp = today + timedelta(days=days_ahead)
    return exp.strftime("%-d %b").upper()

def atm_option(symbol: str, ltp: float, direction: str) -> dict:
    """
    Returns the ATM option contract descriptor.
    direction: "BULLISH" → CALL, "BEARISH" → PUT
    """
    step  = _STRIKE_STEPS.get(symbol, _STRIKE_STEPS["_DEFAULT"])
    atm   = round(ltp / step) * step
    expiry= _expiry_label()
    opt_type = "CALL" if direction == "BULLISH" else "PUT"
    contract = f"{symbol} {expiry} {atm} {opt_type}"
    return {
        "contract":  contract,
        "strike":    atm,
        "opt_type":  opt_type,
        "expiry":    expiry,
    }


# ══════════════════════════════════════════════════════════════════════
#  INTRADAY EXIT ENGINE
# ══════════════════════════════════════════════════════════════════════

def intraday_exits(symbol: str, ltp: float, ohlcv: np.ndarray,
                   direction: str, now: Optional[datetime] = None) -> dict:
    """
    Compute intraday T1, T2, SL with theta-adjusted targets.

    T1 (Quick Scalp)  = entry ± 0.8 × ATR
    T2 (Trend Ride)   = entry ± 1.8 × ATR
    SL (Hard Exit)    = entry ∓ 1.5 × ATR
    All targets × theta_decay_factor to tighten near close.
    """
    if now is None: now = datetime.now()
    atr    = calc_atr(ohlcv, 14)
    if atr == 0: atr = ltp * 0.005   # fallback 0.5%
    theta  = theta_decay_factor(now)
    mins   = minutes_to_close(now)
    signal = theta > 0.0   # False after 3:30 PM

    # Direction multiplier
    sign = 1.0 if direction in ("BULLISH",) else -1.0

    raw_t1 = atr * 0.8
    raw_t2 = atr * 1.8
    raw_sl = atr * 1.5

    t1 = round(ltp + sign * raw_t1 * theta, 2)
    t2 = round(ltp + sign * raw_t2 * theta, 2)
    sl = round(ltp - sign * raw_sl, 2)

    opt = atm_option(symbol, ltp, direction)

    return {
        "signal_ready":  signal and direction in ("BULLISH", "BEARISH"),
        "contract":      opt["contract"],
        "strike":        opt["strike"],
        "opt_type":      opt["opt_type"],
        "expiry":        opt["expiry"],
        "entry":         round(ltp, 2),
        "t1":            t1,
        "t2":            t2,
        "sl":            sl,
        "atr":           round(atr, 2),
        "theta_factor":  round(theta, 2),
        "mins_to_close": mins,
        "theta_note":    _theta_note(theta, mins),
        "risk_reward_t2": round(abs(t2 - ltp) / (abs(sl - ltp) + 1e-9), 2),
    }

def _theta_note(theta: float, mins: int) -> str:
    if theta == 0.0: return "MARKET CLOSED — NO INTRADAY"
    if theta >= 1.0: return "FULL TARGETS ACTIVE"
    if theta >= 0.70: return f"THETA TIGHTENING — {mins} min left"
    if theta >= 0.45: return f"THETA AGGRESSIVE — {mins} min left"
    return f"NEAR EXPIRY — SCALP ONLY — {mins} min"


# ══════════════════════════════════════════════════════════════════════
#  SWING EXIT ENGINE  (6-8 Day)
# ══════════════════════════════════════════════════════════════════════

def swing_exits(symbol: str, ltp: float, ohlcv: np.ndarray,
                direction: str) -> dict:
    """
    Weekly swing parameters:
    Target: +4% to +6% above entry (bullish) or -4% to -6% (bearish).
    Trailing Stop: 20-EMA (recalculated on daily OHLCV).
    Expected Exit Date: 6-8 trading days from today.
    """
    close_arr = ohlcv[:, 3] if len(ohlcv) > 0 else np.array([ltp])
    ema20     = calc_ema20(close_arr[-20:] if len(close_arr)>=20 else close_arr)

    sign = 1.0 if direction == "BULLISH" else -1.0
    tgt_low  = round(ltp * (1 + sign * 0.04), 2)
    tgt_high = round(ltp * (1 + sign * 0.06), 2)

    # Trailing stop
    if direction == "BULLISH":
        trail_stop = round(min(ema20, ltp * 0.97), 2)
    else:
        trail_stop = round(max(ema20, ltp * 1.03), 2)

    # Expected exit date (skip weekends)
    today = date.today(); exit_dt = today; td = 0
    while td < 7:
        exit_dt += timedelta(days=1)
        if exit_dt.weekday() < 5: td += 1

    # Max loss at trailing stop
    max_loss_pct = round(abs(ltp - trail_stop) / (ltp + 1e-9) * 100, 2)
    potential_pct= round(abs(tgt_high - ltp) / (ltp + 1e-9) * 100, 2)

    return {
        "entry":        round(ltp, 2),
        "tgt_low":      tgt_low,
        "tgt_high":     tgt_high,
        "trail_stop":   trail_stop,
        "ema20":        round(ema20, 2),
        "exit_date":    exit_dt.strftime("%d %b %Y"),
        "hold_days":    7,
        "max_loss_pct": max_loss_pct,
        "potential_pct":potential_pct,
        "rr_ratio":     round(potential_pct / (max_loss_pct + 1e-9), 2),
    }
