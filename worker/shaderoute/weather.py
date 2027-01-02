from __future__ import annotations

import calendar
from datetime import date, datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

import requests

from shaderoute.config import load_settings
from shaderoute.db import connect

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY_FIELDS = [
    "temperature_2m", "apparent_temperature", "relative_humidity_2m",
    "cloud_cover", "shortwave_radiation", "uv_index",
]


def route_center() -> tuple[float, float]:
    from shaderoute.config import load_routes
    routes = load_routes()["routes"]
    points = [(route["from_lat"], route["from_lon"]) for route in routes]
    points.extend((route["to_lat"], route["to_lon"]) for route in routes)
    return sum(lat for lat, _ in points) / len(points), sum(lon for _, lon in points) / len(points)


def _get_weather(url: str, params: dict[str, Any]) -> dict[str, Any]:
    response = requests.get(url, params=params, timeout=90)
    response.raise_for_status()
    payload = response.json()
    if "hourly" not in payload or "time" not in payload["hourly"]:
        raise RuntimeError(f"Weather response did not contain hourly data from {url}")
    return payload


def _hourly_records(payload: dict[str, Any], scenario: str, fetched_at: datetime) -> list[tuple]:
    hourly = payload["hourly"]
    records = []
    for index, timestamp in enumerate(hourly["time"]):
        local_dt = datetime.fromisoformat(timestamp)
        if local_dt.tzinfo is None:
            local_dt = local_dt.replace(tzinfo=ZoneInfo(str(payload.get("timezone", "Asia/Kolkata"))))
        def field(name: str):
            values = hourly.get(name)
            return values[index] if values and values[index] is not None else None
        records.append((scenario, local_dt, field("temperature_2m"), field("apparent_temperature"),
                        field("relative_humidity_2m"), field("cloud_cover"),
                        field("shortwave_radiation"), field("uv_index"),
                        "Open-Meteo", fetched_at))
    return records


def _store(scenario: str, records: list[tuple]) -> None:
    if not records:
        raise RuntimeError(f"Open-Meteo returned no hourly records for {scenario}")
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO weather_hourly
            (scenario, ts, temperature, apparent_temperature, relative_humidity,
             cloud_cover, shortwave_radiation, uv_index, source, fetched_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (scenario, ts) DO UPDATE SET
              temperature=excluded.temperature, apparent_temperature=excluded.apparent_temperature,
              relative_humidity=excluded.relative_humidity, cloud_cover=excluded.cloud_cover,
              shortwave_radiation=excluded.shortwave_radiation, uv_index=excluded.uv_index,
              source=excluded.source, fetched_at=excluded.fetched_at""",
            records,
        )


def _recent_forecast(settings: dict[str, Any], now: datetime) -> tuple[int, datetime, str] | None:
    with connect() as connection:
        count, fetched_at, first_day, today_count = connection.execute(
            """SELECT count(*),max(fetched_at),min((ts AT TIME ZONE %s)::date),
            count(*) FILTER (WHERE (ts AT TIME ZONE %s)::date=%s)
            FROM weather_hourly WHERE scenario='live'""",
            (settings["timezone"], settings["timezone"], now.astimezone(ZoneInfo(str(settings["timezone"]))).date()),
        ).fetchone()
    if fetched_at is not None and today_count >= 24 and 0 <= (now - fetched_at).total_seconds() < int(settings["weather_refresh_seconds"]):
        return count, fetched_at, first_day.isoformat()
    return None


def fetch_live_weather() -> int:
    settings = load_settings()
    fetched_at = datetime.now(timezone.utc)
    recent = _recent_forecast(settings, fetched_at)
    if recent is None:
        lat, lon = route_center()
        payload = _get_weather(FORECAST_URL, {
            "latitude": lat, "longitude": lon, "hourly": ",".join(HOURLY_FIELDS),
            "forecast_days": int(settings["weather_forecast_days"]),
            "past_days": 2,
            "timezone": settings["timezone"],
        })
        records = _hourly_records(payload, "live", fetched_at)
        _store("live", records)
        count, data_date = len(records), records[0][1].date().isoformat()
    else:
        count, fetched_at, data_date = recent
    with connect() as connection:
        connection.execute(
            """INSERT INTO sources(name,url,license,attribution,data_date,fetched_at,notes)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT(name) DO UPDATE SET data_date=excluded.data_date,
              fetched_at=excluded.fetched_at,notes=excluded.notes""",
            ("Open-Meteo live forecast", FORECAST_URL, "CC BY 4.0",
             "Weather data by Open-Meteo.com, CC BY 4.0",
             data_date, fetched_at,
             "Seven-day forecast plus two days of provider past-hour data; refreshed at most once per hour. Clouds do not change shadow geometry."),
        )
    return count


def select_summer_replay() -> tuple[date, int]:
    settings = load_settings()
    lat, lon = route_center()
    month = int(settings["summer_replay_month"])
    current_year = datetime.now(ZoneInfo(str(settings["timezone"]))).year
    last_error: Exception | None = None
    for year in range(current_year, current_year - 6, -1):
        start = date(year, month, 1)
        end = date(year, month, calendar.monthrange(year, month)[1])
        try:
            payload = _get_weather(ARCHIVE_URL, {
                "latitude": lat, "longitude": lon,
                "start_date": start.isoformat(), "end_date": end.isoformat(),
                "hourly": ",".join(HOURLY_FIELDS),
                "timezone": settings["timezone"],
            })
            records = _hourly_records(payload, "summer_replay", datetime.now(timezone.utc))
            zone = ZoneInfo(str(settings["timezone"]))
            by_day: dict[date, dict[str, list[float]]] = {}
            for row in records:
                local_time = row[1].astimezone(zone)
                day_values = by_day.setdefault(local_time.date(), {"temperature": [], "cloud": [], "shortwave": []})
                for key, value in (("temperature", row[2]), ("cloud", row[5]), ("shortwave", row[6])):
                    if value is not None:
                        day_values[key].append(float(value))
            candidates = []
            for replay_day, values in by_day.items():
                if len(values["temperature"]) < 18 or len(values["cloud"]) < 18 or len(values["shortwave"]) < 18:
                    continue
                max_temp = max(values["temperature"])
                mean_cloud = sum(values["cloud"]) / len(values["cloud"])
                radiation_kwh = sum(values["shortwave"]) / 1000
                if mean_cloud <= 50 and radiation_kwh >= 4:
                    score = max_temp - mean_cloud * 0.02 + radiation_kwh * 0.1
                    candidates.append((score, replay_day))
            if not candidates:
                raise RuntimeError(f"No hot, mostly clear days in May {year} met the replay criteria")
            replay_day = max(candidates)[1]
            records = [row for row in records if row[1].astimezone(zone).date() == replay_day]
            _store("summer_replay", records)
            with connect() as connection:
                connection.execute(
                    """INSERT INTO sources(name,url,license,attribution,data_date,fetched_at,notes)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT(name) DO UPDATE SET data_date=excluded.data_date, fetched_at=excluded.fetched_at, notes=excluded.notes""",
                    ("Open-Meteo summer replay", ARCHIVE_URL, "CC BY 4.0", "Weather data by Open-Meteo.com", replay_day.isoformat(), datetime.now(timezone.utc),
                     f"Selected from May {year}: hot day with mean hourly cloud cover <=50% and at least 4 kWh/m² daily shortwave radiation."),
                )
            return replay_day, len(records)
        except (requests.RequestException, RuntimeError, KeyError, ValueError) as exc:
            last_error = exc
    raise RuntimeError("Could not retrieve a valid clear/hot May weather replay for the last six years") from last_error
