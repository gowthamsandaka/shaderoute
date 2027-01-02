from contextlib import nullcontext
from datetime import date, timedelta
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine

from shaderoute import routing_model
from shaderoute.routing_model import sampled_exposure


def test_exposure_weights_the_last_partial_five_metre_interval():
    assert sampled_exposure(np.array([0, 5, 10, 12]), np.array([0, 1, 0, 1])) == 7


def test_exposure_rejects_mismatched_or_reversed_samples():
    with pytest.raises(ValueError):
        sampled_exposure(np.array([0, 5]), np.array([1]))
    with pytest.raises(ValueError):
        sampled_exposure(np.array([5, 0]), np.array([0, 1]))


@pytest.mark.parametrize(("include_canopy", "mode"), [(True, "daily"), (False, "daily"), (False, "hour"), (True, "calendar")])
def test_refresh_prepares_next_day_without_recomputing_cached_hours(monkeypatch, tmp_path, include_canopy, mode):
    today = date(2026, 12, 31)
    cached_days = [today - timedelta(days=n) for n in (2, 1, 0)]
    writes = []
    cache = "routing_edge_hours" if include_canopy else "routing_edge_hours_nocanopy"
    tiles = "routing_shadow_tiles" if include_canopy else "routing_shadow_tiles_nocanopy"

    class Connection:
        def execute(self, sql, params=None):
            if "to_regclass" in sql:
                return SimpleNamespace(fetchone=lambda: ("routing_edges",))
            if "SELECT id,samples" in sql:
                return SimpleNamespace(fetchall=lambda: [(1, [[0.25, 0.5, 0], [1.25, 0.5, 5]])])
            if "GROUP BY date" in sql:
                assert cache in sql
                return SimpleNamespace(fetchall=lambda: [(day, h) for day in cached_days for h in range(24)])
            if "SELECT DISTINCT date" in sql:
                assert tiles in sql
                return SimpleNamespace(fetchall=lambda: [(day, h) for day in cached_days for h in (8, 12, 16)])
            if sql.startswith("CREATE TEMP TABLE"):
                return None
            if sql.startswith("INSERT INTO"):
                assert f"INSERT INTO {cache}(" in sql or f"INSERT INTO {tiles}" in sql
                return None
            assert sql.startswith("DELETE FROM routing_")
            return None

        def cursor(self):
            return nullcontext(self)

        def copy(self, sql):
            if "sr_edge_stage" in sql:
                return nullcontext(SimpleNamespace(write_row=writes.append))
            assert "sr_tile_stage" in sql
            return nullcontext(SimpleNamespace(write_row=lambda row: None))

    monkeypatch.setattr(routing_model, "connect", lambda: nullcontext(Connection()))
    monkeypatch.setattr(routing_model, "DATA_ROOT", tmp_path)
    (tmp_path / "surface_height_nocanopy.tif").touch()
    monkeypatch.setattr(routing_model, "load_settings", lambda: {
        "timezone": "Asia/Kolkata", "grid_resolution_m": 2,
        "sunrise_elevation_threshold_deg": 3, "shadow_ray_max_distance_m": 600,
    })
    monkeypatch.setattr(routing_model.Transformer, "from_crs",
                        lambda *args, **kwargs: SimpleNamespace(transform=lambda x, y: (x, y)))
    monkeypatch.setattr(routing_model.rasterio, "open", lambda path: nullcontext(
        SimpleNamespace(read=lambda index: np.zeros((1, 2)), transform=Affine(1, 0, 0, 0, -1, 1))))
    monkeypatch.setattr(routing_model, "solar_position", lambda *args: (0, 90))
    monkeypatch.setattr(routing_model, "compute_shadow_mask", lambda *args: np.array([[1, 0]]))

    only_hour = (today + timedelta(days=1), 12) if mode == "hour" else None
    calendar_day = today + timedelta(days=1) if mode == "calendar" else None
    expected_hours = {12} if mode == "hour" else set(range(6, 19)) if mode == "calendar" else set(range(24))
    assert routing_model.refresh_edge_hours(today, include_canopy, only_hour, calendar_day) == len(expected_hours)
    assert {row[1] for row in writes} == {date(2027, 1, 1)}
    assert {row[2] for row in writes} == expected_hours
