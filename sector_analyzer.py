"""
sector_analyzer.py
==================
• Builds Sectoral Strength Index (SSI) from live price ticks
• Identifies Booming / Lagging sectors
• Computes Top Gainers / Losers across NSE 500
"""

import logging
import time
from collections import defaultdict
from typing import Optional

import numpy as np
from dhan_engine import SECTOR_MAP, SECURITY_NAMES

log = logging.getLogger(__name__)


class SectorAnalyzer:
    """
    Maintains an in-memory state of prices, open prices, and % changes
    for all tracked securities and aggregates them by sector.
    """

    def __init__(self):
        self._prices:     dict[str, float]  = {}   # sid → current LTP
        self._open:       dict[str, float]  = {}   # sid → day-open price
        self._volumes:    dict[str, int]    = {}   # sid → volume
        self._timestamps: dict[str, float]  = {}   # sid → last-update ts

    # -----------------------------------------------------------------------
    # Tick ingestion
    # -----------------------------------------------------------------------
    def on_tick(self, security_id: str, ltp: float, volume: int = 0) -> None:
        sid = str(security_id)
        self._prices[sid]     = ltp
        self._volumes[sid]    = volume
        self._timestamps[sid] = time.time()
        # Store open price on first tick of the session
        if sid not in self._open and ltp:
            self._open[sid] = ltp

    def set_open_price(self, security_id: str, open_price: float) -> None:
        self._open[str(security_id)] = open_price

    # -----------------------------------------------------------------------
    # % Change helpers
    # -----------------------------------------------------------------------
    def pct_change(self, sid: str) -> Optional[float]:
        sid = str(sid)
        cur  = self._prices.get(sid)
        prev = self._open.get(sid)
        if cur and prev and prev != 0:
            return round((cur - prev) / prev * 100, 2)
        return None

    # -----------------------------------------------------------------------
    # Sectoral Strength Index
    # -----------------------------------------------------------------------
    def sectoral_strength(self) -> list[dict]:
        """
        Returns list of sector dicts sorted by SSI descending:
        [{sector, ssi, count, color}, ...]
        """
        bucket: dict[str, list[float]] = defaultdict(list)

        for sid, sector in SECTOR_MAP.items():
            chg = self.pct_change(sid)
            if chg is not None:
                bucket[sector].append(chg)

        result = []
        for sector, changes in bucket.items():
            ssi = round(np.mean(changes), 3)
            result.append({
                "sector":  sector,
                "ssi":     ssi,
                "count":   len(changes),
                "color":   _ssi_color(ssi),
                "changes": changes,
            })

        result.sort(key=lambda x: x["ssi"], reverse=True)
        return result

    # -----------------------------------------------------------------------
    # Top Gainers / Losers
    # -----------------------------------------------------------------------
    def top_gainers_losers(self, n: int = 10) -> dict:
        ranked = []
        for sid in self._prices:
            chg = self.pct_change(sid)
            if chg is not None:
                ranked.append({
                    "security_id": sid,
                    "name":   SECURITY_NAMES.get(sid, sid),
                    "ltp":    self._prices[sid],
                    "change": chg,
                    "sector": SECTOR_MAP.get(sid, "Other"),
                })

        ranked.sort(key=lambda x: x["change"], reverse=True)
        return {
            "gainers": ranked[:n],
            "losers":  list(reversed(ranked[-n:])),
        }

    # -----------------------------------------------------------------------
    # Dashboard snapshot (called by Flask every 30 s)
    # -----------------------------------------------------------------------
    def snapshot(self) -> dict:
        return {
            "sectors":            self.sectoral_strength(),
            **self.top_gainers_losers(),
            "total_tracked":      len(self._prices),
            "booming_sector":     self._booming_sector(),
        }

    def _booming_sector(self) -> str:
        ss = self.sectoral_strength()
        return ss[0]["sector"] if ss else "—"


# ---------------------------------------------------------------------------
# Colour helper (green → red scale)
# ---------------------------------------------------------------------------
def _ssi_color(ssi: float) -> str:
    if ssi >= 1.5:   return "#00e676"   # strong green
    if ssi >= 0.5:   return "#69f0ae"   # light green
    if ssi >= 0:     return "#b2dfdb"   # near-neutral green
    if ssi >= -0.5:  return "#ffcc80"   # near-neutral orange
    if ssi >= -1.5:  return "#ef9a9a"   # light red
    return "#d32f2f"                    # deep red
