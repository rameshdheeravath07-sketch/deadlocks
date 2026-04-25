"""
features/feature_engine.py
Zero-allocation feature engineering.
Input  : raw tick ring-buffer (numpy structured array)
Output : np.ndarray shape (32,) – dtype float32
"""
import numpy as np

_EPS = 1e-9

# ── Ring buffer dtype ─────────────────────────────────────────────────────────
TICK_DTYPE = np.dtype([
    ("ts",    "f8"),   # unix timestamp
    ("ltp",   "f4"),   # last traded price
    ("vol",   "f4"),   # volume
    ("bid",   "f4"),
    ("ask",   "f4"),
    ("oi",    "f4"),   # open interest (FnO)
])

RING_SIZE = 512   # keep last 512 ticks per symbol


class RingBuffer:
    """Pre-allocated ring buffer – zero heap allocation on write."""
    __slots__ = ("_buf", "_idx", "_full")

    def __init__(self):
        self._buf  = np.zeros(RING_SIZE, dtype=TICK_DTYPE)
        self._idx  = 0
        self._full = False

    def push(self, ts: float, ltp: float, vol: float,
             bid: float, ask: float, oi: float) -> None:
        b = self._buf[self._idx]
        b["ts"]  = ts;  b["ltp"] = ltp; b["vol"] = vol
        b["bid"] = bid; b["ask"] = ask; b["oi"]  = oi
        self._idx = (self._idx + 1) % RING_SIZE
        if self._idx == 0:
            self._full = True

    def snapshot(self) -> np.ndarray:
        """Return ordered view from oldest to newest."""
        if self._full:
            return np.roll(self._buf, -self._idx)
        return self._buf[: self._idx]


def _ema(arr: np.ndarray, span: int) -> float:
    if len(arr) < 2:
        return float(arr[-1]) if len(arr) else 0.0
    k = 2.0 / (span + 1)
    e = float(arr[0])
    for v in arr[1:]:
        e = v * k + e * (1 - k)
    return e


def _rsi(closes: np.ndarray, period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0
    diff  = np.diff(closes[-period - 1:]).astype("f4")
    gain  = np.where(diff > 0, diff, 0.0).mean() + _EPS
    loss  = np.where(diff < 0, -diff, 0.0).mean() + _EPS
    return 100.0 - 100.0 / (1.0 + gain / loss)


def _atr(buf: np.ndarray, period: int = 14) -> float:
    n = min(len(buf), period + 1)
    if n < 2:
        return 0.0
    ltps  = buf[-n:]["ltp"]
    highs = ltps; lows = ltps          # tick data – use ltp as proxy
    tr    = np.abs(np.diff(ltps))
    return float(tr.mean()) if len(tr) else 0.0


def _vwap(buf: np.ndarray) -> float:
    ltps = buf["ltp"].astype("f8")
    vols = buf["vol"].astype("f8")
    tot  = vols.sum() + _EPS
    return float((ltps * vols).sum() / tot)


def _spread_bps(bid: float, ask: float) -> float:
    mid = (bid + ask) / 2.0 + _EPS
    return (ask - bid) / mid * 10_000.0


def extract_features(ring: RingBuffer,
                     macro_crude: float = 0.0,
                     macro_usdinr: float = 0.0) -> np.ndarray:
    """
    Returns float32 array of shape (32,).
    MUST NOT create any DataFrame – runs on the hot WebSocket path.
    """
    feat = np.zeros(32, dtype=np.float32)
    snap = ring.snapshot()
    n    = len(snap)
    if n < 5:
        return feat            # not enough data yet

    ltp  = snap["ltp"]
    vol  = snap["vol"]
    bid  = float(snap[-1]["bid"])
    ask  = float(snap[-1]["ask"])
    oi   = snap["oi"]
    curr = float(ltp[-1])

    # ── Price features [0-7] ──────────────────────────────────────────────────
    feat[0]  = curr
    feat[1]  = _ema(ltp, 9)
    feat[2]  = _ema(ltp, 21)
    feat[3]  = _ema(ltp, 55)
    feat[4]  = (curr - feat[2]) / (feat[2] + _EPS)          # deviation from EMA21
    feat[5]  = (feat[1] - feat[3]) / (feat[3] + _EPS)       # momentum ratio
    feat[6]  = float(ltp[-min(n,5):].max() - ltp[-min(n,5):].min())  # 5-tick range
    feat[7]  = float(np.log(curr / (float(ltp[0]) + _EPS) + _EPS))  # log-return

    # ── Volume features [8-13] ────────────────────────────────────────────────
    feat[8]  = float(vol[-1])
    feat[9]  = float(vol[-min(n,20):].mean() + _EPS)
    feat[10] = feat[8] / feat[9]                             # volume ratio
    feat[11] = float(np.log(feat[10] + _EPS))               # log-vol ratio
    feat[12] = float((vol[-min(n,5):]).sum())                # 5-tick cumulative
    feat[13] = float(_vwap(snap[-min(n,50):]))               # 50-tick VWAP

    # ── Momentum / Oscillators [14-19] ───────────────────────────────────────
    feat[14] = _rsi(ltp, 14)
    feat[15] = _rsi(ltp,  7)
    feat[16] = _ema(ltp,12) - _ema(ltp,26)                  # MACD line
    feat[17] = feat[16] - _ema(ltp[-9:], 9)                 # MACD signal approx
    feat[18] = _atr(snap, 14)
    feat[19] = (curr - feat[13]) / (feat[13] + _EPS)        # VWAP deviation

    # ── Order book [20-23] ────────────────────────────────────────────────────
    feat[20] = bid
    feat[21] = ask
    feat[22] = _spread_bps(bid, ask)
    feat[23] = (ask - bid) / (curr + _EPS) * 100            # spread % of price

    # ── Open Interest [24-26] ─────────────────────────────────────────────────
    feat[24] = float(oi[-1]) if len(oi) else 0.0
    feat[25] = float(oi[-1] - oi[0]) / (float(oi[0]) + _EPS) if n > 1 else 0.0
    feat[26] = float(oi[-min(n,20):].mean()) if n else 0.0  # OI avg

    # ── Macro inputs [27-28] ──────────────────────────────────────────────────
    feat[27] = macro_crude
    feat[28] = macro_usdinr

    # ── Volatility [29-30] ────────────────────────────────────────────────────
    if n > 1:
        rets      = np.diff(np.log(ltp[-min(n,30):] + _EPS))
        feat[29]  = float(rets.std())                        # realised vol
        feat[30]  = float(np.abs(rets).mean())              # mean-abs-return
    else:
        feat[29] = feat[30] = 0.0

    # ── Trend strength [31] ───────────────────────────────────────────────────
    # Normalised price position in 50-tick range
    hi = float(ltp[-min(n,50):].max()) + _EPS
    lo = float(ltp[-min(n,50):].min())
    feat[31] = (curr - lo) / (hi - lo) if hi > lo else 0.5

    return feat
