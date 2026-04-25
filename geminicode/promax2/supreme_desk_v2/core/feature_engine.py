"""
core/feature_engine.py
=======================
32 pure-NumPy features extracted from RingBuffer.
Called ONLY inside BrainProcess — zero DataFrame, zero Pandas.
"""
import numpy as np
from core.ring_buffer import RingBuffer

_EPS = 1e-9


def _ema(arr: np.ndarray, span: int) -> float:
    if len(arr) < 2:
        return float(arr[-1]) if len(arr) else 0.0
    k = 2.0 / (span + 1)
    v = float(arr[0])
    for x in arr[1:]:
        v = x * k + v * (1 - k)
    return v


def _rsi(c: np.ndarray, p: int = 14) -> float:
    if len(c) < p + 1:
        return 50.0
    d  = np.diff(c[-(p + 1):]).astype("f4")
    up = np.where(d > 0, d, 0.0).mean() + _EPS
    dn = np.where(d < 0, -d, 0.0).mean() + _EPS
    return 100.0 - 100.0 / (1.0 + up / dn)


def _atr(buf: np.ndarray, p: int = 14) -> float:
    n = min(len(buf), p + 1)
    if n < 2:
        return 0.0
    return float(np.abs(np.diff(buf[-n:]["ltp"])).mean())


def _vwap(buf: np.ndarray) -> float:
    lt = buf["ltp"].astype("f8")
    vo = buf["vol"].astype("f8")
    return float((lt * vo).sum() / (vo.sum() + _EPS))


def featurize(ring: RingBuffer,
              macro_crude: float = 0.0,
              macro_usdinr: float = 0.0) -> np.ndarray:
    """Returns float32 array shape (32,). No DataFrame. Hot path safe."""
    feat = np.zeros(32, dtype=np.float32)
    snap = ring.snapshot()
    n    = len(snap)
    if n < 5:
        return feat

    ltp = snap["ltp"]
    vol = snap["vol"]
    oi  = snap["oi"]
    bid = float(snap[-1]["bid"])
    ask = float(snap[-1]["ask"])
    cur = float(ltp[-1])

    # Price / trend [0-8]
    feat[0]  = cur
    feat[1]  = _ema(ltp, 9)
    feat[2]  = _ema(ltp, 21)
    feat[3]  = _ema(ltp, 55)
    feat[4]  = (cur - feat[2]) / (feat[2] + _EPS)
    feat[5]  = (feat[1] - feat[3]) / (feat[3] + _EPS)
    feat[6]  = float(ltp[-min(n, 5):].max() - ltp[-min(n, 5):].min())
    feat[7]  = float(np.log(cur / (float(ltp[0]) + _EPS) + _EPS))
    feat[8]  = (cur - float(ltp[-min(n, 20):].mean())) / (float(ltp[-min(n, 20):].mean()) + _EPS)

    # Volume [9-14]
    feat[9]  = float(vol[-1])
    feat[10] = float(vol[-min(n, 20):].mean() + _EPS)
    feat[11] = feat[9] / feat[10]
    feat[12] = float(np.log(feat[11] + _EPS))
    feat[13] = float(vol[-min(n, 5):].sum())
    feat[14] = float(_vwap(snap[-min(n, 50):]))

    # Oscillators [15-19]
    feat[15] = _rsi(ltp, 14)
    feat[16] = _rsi(ltp, 7)
    ema12    = _ema(ltp, 12)
    ema26    = _ema(ltp, 26)
    feat[17] = ema12 - ema26
    feat[18] = feat[17] - _ema(ltp[-9:], 9)
    feat[19] = _atr(snap, 14)

    # VWAP deviation [20]
    feat[20] = (cur - feat[14]) / (feat[14] + _EPS)

    # Order book [21-23]
    feat[21] = bid
    feat[22] = ask
    mid      = (bid + ask) / 2.0 + _EPS
    feat[23] = (ask - bid) / mid * 10_000.0

    # Open interest [24-26]
    feat[24] = float(oi[-1]) if len(oi) else 0.0
    feat[25] = (float(oi[-1]) - float(oi[0])) / (float(oi[0]) + _EPS) if n > 1 else 0.0
    feat[26] = float(oi[-min(n, 20):].mean()) if n else 0.0

    # Macro [27-28]
    feat[27] = macro_crude
    feat[28] = macro_usdinr

    # Volatility [29-30]
    if n > 1:
        rets     = np.diff(np.log(ltp[-min(n, 30):] + _EPS))
        feat[29] = float(rets.std())
        feat[30] = float(np.abs(rets).mean())

    # Price position in 50-tick range [31]
    hi       = float(ltp[-min(n, 50):].max()) + _EPS
    lo       = float(ltp[-min(n, 50):].min())
    feat[31] = (cur - lo) / (hi - lo) if hi > lo else 0.5

    return np.nan_to_num(feat, nan=0.0, posinf=0.0, neginf=0.0)


def build_seq(ring: RingBuffer, seq_len: int = 30) -> np.ndarray:
    """Returns (seq_len, 10) float32 sequence for deep models. No DataFrame."""
    snap = ring.snapshot()
    n    = len(snap)
    if n < seq_len + 2:
        return np.zeros((seq_len, 10), dtype=np.float32)
    ltp = snap["ltp"].astype("f8")
    vol = snap["vol"].astype("f8")
    rows = []
    for i in range(max(0, n - seq_len), n):
        pc  = ltp[i - 1] + _EPS if i > 0 else ltp[0] + _EPS
        va  = vol[max(0, i - 20):i].mean() + _EPS
        rows.append([
            (ltp[i] - pc) / pc,
            (ltp[i] - ltp[max(0, i - 5):i + 1].mean()) / pc,
            (ltp[i] - ltp[max(0, i - 20):i + 1].mean()) / pc,
            vol[i] / va - 1,
            float(ltp[i] > pc),
            float(vol[i] > va),
            ltp[max(0, i - 4):i + 1].max() / pc - 1,
            ltp[max(0, i - 4):i + 1].min() / pc - 1,
            (ltp[i] - ltp[max(0, i - 9):i].mean()) / pc if i >= 9 else 0.0,
            float(snap["oi"][i]) / (float(snap["oi"][max(0, i - 20):i].mean()) + _EPS) - 1,
        ])
    arr = np.array(rows, dtype=np.float32)
    if len(arr) < seq_len:
        arr = np.vstack([np.zeros((seq_len - len(arr), 10), dtype=np.float32), arr])
    return arr[-seq_len:]
