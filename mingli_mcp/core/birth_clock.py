"""Resolve a birth once on the civil, term-table and chart time axes."""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict

from mingli_mcp.utils.solar_time import calculate_time_index

HOUR_BY_TIME_INDEX = {i: min(i * 2, 23) for i in range(13)}


@dataclass(frozen=True)
class BirthClock:
    civil: datetime
    chart: datetime
    utc_offset: float
    exact: bool

    @property
    def term(self) -> datetime:
        return self.civil + timedelta(hours=8 - self.utc_offset)

    @property
    def index(self) -> int:
        return calculate_time_index(self.chart.hour, self.chart.minute)

    def describe(self) -> Dict[str, Any]:
        return {
            "version": 4,
            "civil": self.civil.isoformat(timespec="minutes"),
            "utc_offset": self.utc_offset,
            "chart": self.chart.isoformat(timespec="minutes"),
            "term_utc8": self.term.isoformat(timespec="minutes"),
            "time_index": self.index,
            "precision": "minute" if self.exact else "period",
        }


def resolve_birth_clock(info: Dict[str, Any]) -> BirthClock:
    """Preserve the recorded local instant, even when solar time crosses midnight."""
    year, month, day = map(int, info["date"].split("-"))
    if info.get("calendar") == "lunar":
        from lunar_python import Lunar

        solar = Lunar.fromYmd(year, -month if info.get("is_leap_month") else month, day).getSolar()
        year, month, day = solar.getYear(), solar.getMonth(), solar.getDay()

    hour = info.get("birth_hour")
    minute = info.get("birth_minute")
    exact = hour is not None and minute is not None
    if hour is None:
        hour = info.get("hour", HOUR_BY_TIME_INDEX[int(info.get("time_index", 0))])
    civil = datetime(year, month, day, hour, minute or 0)
    offset = 8.0 if info.get("utc_offset") is None else float(info["utc_offset"])
    chart = civil
    if info.get("use_solar_time") and info.get("longitude") is not None:
        # Same approximation and date as src/lib/solar-time.ts, without rounding
        # the longitude and equation-of-time terms before adding them.
        b = 2 * math.pi * (civil.timetuple().tm_yday - 81) / 365
        equation = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
        chart += timedelta(minutes=(float(info["longitude"]) - offset * 15) * 4 + equation)
    return BirthClock(civil, chart, offset, exact)
