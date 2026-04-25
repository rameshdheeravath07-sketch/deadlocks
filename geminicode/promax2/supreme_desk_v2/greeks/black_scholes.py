"""
greeks/black_scholes.py
========================
Pure-NumPy Black-Scholes Greeks. No SciPy.
N(x): Abramowitz & Stegun §26.2.17  — max |error| < 7.5e-8
Called inside BrainProcess only (never on Flask thread).
"""
import math
from datetime import datetime, date, timedelta
from typing import Optional

_S2PI      = math.sqrt(2.0 * math.pi)
RISK_FREE  = 0.068   # RBI repo rate


def _ncdf(x: float) -> float:
    s = 1.0 if x >= 0 else -1.0
    x = abs(x)
    t = 1.0 / (1.0 + 0.2316419 * x)
    p = t * (0.319381530
          + t * (-0.356563782
          + t * (1.781477937
          + t * (-1.821255978
          + t * 1.330274429))))
    return 0.5 + s * (0.5 - math.exp(-0.5 * x * x) / _S2PI * p)


def _npdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / _S2PI


def _next_thursday() -> date:
    t = date.today()
    d = (3 - t.weekday()) % 7
    return t + timedelta(days=d if d else 7)


def time_to_expiry(expiry: Optional[date] = None) -> float:
    if expiry is None:
        expiry = _next_thursday()
    now  = datetime.now()
    exp  = datetime(expiry.year, expiry.month, expiry.day, 15, 30)
    secs = max((exp - now).total_seconds(), 0.0)
    return max(secs / (252.0 * 24 * 3600), 1.0 / (252 * 24))


def greeks(S: float, K: float, T: float, r: float,
           sigma: float, opt: str = "CE") -> dict:
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "price": 0.0}
    sq   = math.sqrt(T)
    d1   = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * sq)
    d2   = d1 - sigma * sq
    disc = math.exp(-r * T)
    npd1 = _npdf(d1)
    gamma = npd1 / (S * sigma * sq)
    vega  = S * npd1 * sq / 100.0
    if opt.upper() in ("CE", "CALL", "C"):
        price = S * _ncdf(d1) - K * disc * _ncdf(d2)
        delta = _ncdf(d1)
        theta = (-(S * npd1 * sigma) / (2 * sq) - r * K * disc * _ncdf(d2)) / 365.0
    else:
        price = K * disc * _ncdf(-d2) - S * _ncdf(-d1)
        delta = _ncdf(d1) - 1.0
        theta = (-(S * npd1 * sigma) / (2 * sq) + r * K * disc * _ncdf(-d2)) / 365.0
    return {
        "delta": round(delta, 4), "gamma": round(gamma, 6),
        "theta": round(theta, 4), "vega":  round(vega, 4),
        "price": round(price, 2),
    }


def atm_strike(spot: float, symbol: str = "") -> float:
    steps = {"NIFTY": 50, "BANKNIFTY": 100, "FINNIFTY": 50, "MIDCPNIFTY": 25}
    step  = steps.get(symbol.upper(), 5.0)
    return round(spot / step) * step


def theta_factor(now: Optional[datetime] = None) -> float:
    if now is None:
        now = datetime.now()
    h, m = now.hour, now.minute
    if h < 9 or (h == 9 and m < 15):   return 1.0
    if h > 15 or (h == 15 and m >= 30): return 0.0
    rem = (15 - h) * 60 + (30 - m)
    return 1.0 if rem > 90 else 0.70 if rem > 60 else 0.45 if rem > 30 else 0.20 if rem > 10 else 0.05


def theta_adj_target(base: float, theta_day: float,
                     now: Optional[datetime] = None) -> float:
    if now is None:
        now = datetime.now()
    close = now.replace(hour=15, minute=30, second=0)
    mins  = max((close - now).total_seconds() / 60.0, 0.0)
    frac  = max(1.0 - mins / 375.0, 0.0)
    return round(max(base - abs(theta_day) * frac, 0.0), 2)


def minutes_to_close(now: Optional[datetime] = None) -> int:
    if now is None:
        now = datetime.now()
    close = now.replace(hour=15, minute=30, second=0)
    return max(0, int((close - now).total_seconds() / 60))
