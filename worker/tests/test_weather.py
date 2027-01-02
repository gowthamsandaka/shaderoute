import os
from datetime import datetime, timezone
from unittest.mock import patch

import pytest
import requests

from shaderoute.weather import _hourly_records, fetch_live_weather
from shaderoute.db import connect, pipeline_run


def test_weather_failure_does_not_store_replacement_data():
    with patch("shaderoute.weather.load_settings", return_value={"weather_forecast_days": 7, "timezone": "Asia/Kolkata"}), \
         patch("shaderoute.weather.route_center", return_value=(13.04, 80.24)), \
         patch("shaderoute.weather._recent_forecast", return_value=None), \
         patch("shaderoute.weather._get_weather", side_effect=requests.ConnectionError("offline")), \
         patch("shaderoute.weather._store") as store:
        with pytest.raises(requests.ConnectionError, match="offline"):
            fetch_live_weather()
        store.assert_not_called()


def test_weather_preserves_zero_cloud_cover_and_local_timezone():
    records = _hourly_records(
        {"timezone": "Asia/Kolkata", "hourly": {
            "time": ["2026-05-21T12:00"], "cloud_cover": [0], "temperature_2m": [34],
        }},
        "summer_replay", datetime(2026, 12, 31, tzinfo=timezone.utc),
    )
    assert records[0][5] == 0
    assert records[0][1].utcoffset().total_seconds() == 19800
    assert records[0][3] is None


def test_forecast_requests_the_two_day_time_picker_history():
    with patch("shaderoute.weather.load_settings", return_value={"weather_forecast_days": 7, "timezone": "Asia/Kolkata"}), \
         patch("shaderoute.weather.route_center", return_value=(13.04, 80.24)), \
         patch("shaderoute.weather._recent_forecast", return_value=None), \
         patch("shaderoute.weather._get_weather", side_effect=requests.ConnectionError("stop after request")) as get:
        with pytest.raises(requests.ConnectionError):
            fetch_live_weather()
        assert get.call_args.args[1]["past_days"] == 2


@pytest.mark.skipif(os.environ.get("SHADEROUTE_INTEGRATION") != "1", reason="requires initialized PostGIS")
def test_blocked_weather_api_keeps_last_good_data_and_records_failure():
    with connect() as connection:
        before = connection.execute("SELECT * FROM weather_hourly ORDER BY scenario,ts").fetchall()
    assert before
    with patch("shaderoute.weather._recent_forecast", return_value=None), \
         patch("requests.get", side_effect=requests.ConnectionError("intentional weather outage test")):
        with pytest.raises(requests.ConnectionError):
            with pipeline_run("weather_outage_validation"):
                fetch_live_weather()
    with connect() as connection:
        after = connection.execute("SELECT * FROM weather_hourly ORDER BY scenario,ts").fetchall()
        status, message = connection.execute(
            "SELECT status,message FROM pipeline_runs WHERE job='weather_outage_validation' ORDER BY run_id DESC LIMIT 1"
        ).fetchone()
    assert after == before
    assert status == "failure"
    assert "intentional weather outage test" in message


def test_restart_reuses_recent_forecast_without_another_api_call():
    with patch("shaderoute.weather.load_settings", return_value={"timezone": "Asia/Kolkata"}), \
         patch("shaderoute.weather._recent_forecast", return_value=(168, datetime.now(timezone.utc), "2026-12-31")), \
         patch("shaderoute.weather._get_weather") as get, \
         patch("shaderoute.weather.connect"):
        assert fetch_live_weather() == 168
    get.assert_not_called()
