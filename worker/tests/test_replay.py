import os
from unittest.mock import patch

import pytest
import requests

from shaderoute.cli import _initialized
from shaderoute.db import connect, pipeline_run
from shaderoute.route_analysis import compute_summaries

pytestmark = pytest.mark.skipif(
    os.environ.get("SHADEROUTE_INTEGRATION") != "1", reason="requires initialized PostGIS and cached rasters"
)


def _replay_snapshot():
    with connect() as connection:
        return connection.execute(
            """SELECT route_id,date,hour_local,shade_fraction,sun_minutes,heat_sun_minutes
            FROM route_hour_summary WHERE scenario='summer_replay' ORDER BY route_id,date,hour_local"""
        ).fetchall()


def test_replay_recomputes_from_cached_data_without_weather_api():
    before = _replay_snapshot()
    assert len(before) == 104
    with patch("requests.get", side_effect=requests.ConnectionError("network intentionally blocked")):
        assert _initialized()
        with pipeline_run("offline_replay_validation") as run:
            run["rows"] = compute_summaries("summer_replay", before[0][1])
        assert run["rows"] == 104
    assert _replay_snapshot() == before
