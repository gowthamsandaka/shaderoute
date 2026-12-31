from __future__ import annotations

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pandas as pd
import pvlib


def solar_position(day: date, hour_local: int, latitude: float, longitude: float, timezone_name: str) -> tuple[float, float]:
    if not 0 <= hour_local <= 23:
        raise ValueError("hour_local must be between 0 and 23")
    local = datetime.combine(day, time(hour_local), tzinfo=ZoneInfo(timezone_name))
    position = pvlib.solarposition.get_solarposition(pd.DatetimeIndex([local]), latitude, longitude).iloc[0]
    return float(position["azimuth"]), float(position["apparent_elevation"])


def has_direct_sun(elevation_deg: float, threshold_deg: float = 3.0) -> bool:
    return elevation_deg > threshold_deg
