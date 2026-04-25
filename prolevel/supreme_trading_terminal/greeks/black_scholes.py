"""
greeks/black_scholes.py
Pure-NumPy Black-Scholes for live Delta, Theta, Gamma, Vega.
No SciPy dependency – uses Abramowitz & Stegun approximation for N(x).
"""
import numpy as np
from datetime import datetime
import pytz

IST = pytz.timezone("Asia/Kolkata")
_SQRT2PI = np.sqrt(2.0 * np.pi)
_CLOSE_H, _CLOSE_M = 15, 30


def _norm_cdf(x: float) -> float:
    """Abramowitz & Stegun §26.2.17 – max |error| < 7.5e-8."""
    sign = 1.0 if x >= 0 else -1.0
    x    = abs(x)
    t    = 1.0 / (1.0 + 0.2316419 * x)
    poly = t * (0.319381530
             + t * (-0.356563782
             + t * (1.781477937
             + t * (-1.821255978
             + t * 1.330274429))))
    return 0.5 + sign * (0.5 - np.exp(-0.5 * x * x) / _SQRT2PI * poly)


def _norm_pdf(x: float) -> float:
    return np.exp(-0.5 * x * x) / _SQRT2PI


def time_to_expiry_years(expiry_date: datetime) -> float:
    """Returns fraction of year remaining; floors to 1/252 on expiry day."""
    now       = datetime.now(IST)
    exp_close = expiry_date.replace(hour=_CLOSE_H, minute=_CLOSE_M,
                                    second=0, tzinfo=IST)
    delta_sec = max((exp_close - now).total_seconds(), 0.0)
    return max(delta_sec / (252.0 * 24.0 * 3600.0), 1.0 / (252.0 * 24.0))


def minutes_to_close() -> float:
    now = datetime.now(IST)
    close_today = now.replace(hour=_CLOSE_H, minute=_CLOSE_M, second=0)
    diff = (close_today - now).total_seconds() / 60.0
    return max(diff, 0.0)


def greeks(S: float, K: float, T: float, r: float,
           sigma: float, option_type: str = "CE") -> dict:
    """
    S     – spot price
    K     – strike
    T     – time to expiry in years
    r     – risk-free rate (annual)
    sigma – implied volatility (annual, decimal e.g. 0.20)
    option_type – "CE" or "PE"

    Returns dict with keys: delta, gamma, theta, vega, price
    """
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return dict(delta=0.0, gamma=0.0, theta=0.0, vega=0.0, price=0.0)

    sqrt_T   = np.sqrt(T)
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * sqrt_T)
    d2 = d1 - sigma * sqrt_T

    nd1  = _norm_cdf(d1)
    nd2  = _norm_cdf(d2)
    nd1_ = _norm_cdf(-d1)
    nd2_ = _norm_cdf(-d2)
    npd1 = _norm_pdf(d1)
    disc = np.exp(-r * T)

    gamma = npd1 / (S * sigma * sqrt_T)
    vega  = S * npd1 * sqrt_T / 100.0       # per 1% move in IV

    if option_type.upper() in ("CE", "CALL", "C"):
        price = S * nd1 - K * disc * nd2
        delta = nd1
        theta = (-(S * npd1 * sigma) / (2 * sqrt_T)
                 - r * K * disc * nd2) / 365.0
    else:
        price = K * disc * nd2_ - S * nd1_
        delta = nd1 - 1.0
        theta = (-(S * npd1 * sigma) / (2 * sqrt_T)
                 + r * K * disc * nd2_) / 365.0

    return dict(
        delta = round(delta, 4),
        gamma = round(gamma, 6),
        theta = round(theta, 4),   # daily decay in INR
        vega  = round(vega, 4),
        price = round(price, 2),
    )


def atm_strike(spot: float, step: float = 50.0) -> float:
    """Round spot to nearest option strike step."""
    return round(spot / step) * step


def theta_adjusted_target(base_target: float, theta_per_day: float,
                           position_type: str = "CE") -> float:
    """
    Reduce target linearly as market close approaches.
    theta_per_day is negative for long options.
    """
    mins_left   = minutes_to_close()
    day_fraction = max(1.0 - mins_left / 375.0, 0.0)   # 375 min trading day
    decay        = abs(theta_per_day) * day_fraction
    return round(max(base_target - decay, 0.0), 2)
