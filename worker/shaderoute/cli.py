from __future__ import annotations

import argparse
import json
import logging
import time
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from shaderoute.config import DATA_ROOT, configuration_fingerprint, load_routes, load_settings
from shaderoute.db import connect, pipeline_run
from shaderoute.height_grid import build_height_grid
from shaderoute.load_osm import load_osm
from shaderoute.route_analysis import build_routes, compute_summaries
from shaderoute.weather import fetch_live_weather, select_summer_replay

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
LOG = logging.getLogger("shaderoute")


def _source(name: str, url: str, license_name: str, attribution: str, notes: str, data_date: str | None = None) -> None:
    with connect() as connection:
        connection.execute(
            """INSERT INTO sources(name,url,license,attribution,data_date,fetched_at,notes)
            VALUES (%s,%s,%s,%s,%s,now(),%s)
            ON CONFLICT(name) DO UPDATE SET url=excluded.url,license=excluded.license,
              attribution=excluded.attribution,data_date=excluded.data_date,
              fetched_at=excluded.fetched_at,notes=excluded.notes""",
            (name, url, license_name, attribution, data_date, notes),
        )


def _coverage(metric: str, value: float, notes: str = "") -> None:
    with connect() as connection:
        connection.execute(
            """INSERT INTO coverage(metric,value,notes,measured_at) VALUES (%s,%s,%s,now())
            ON CONFLICT(metric) DO UPDATE SET value=excluded.value,notes=excluded.notes,measured_at=excluded.measured_at""",
            (metric, value, notes),
        )


def initialize() -> None:
    settings = load_settings()
    LOG.info("Building 2 m surface-height grid from public Chennai data")
    with pipeline_run("build_surface_height") as run:
        _, height_metadata = build_height_grid()
        run["rows"] = int(height_metadata["shape"][0] * height_metadata["shape"][1])
    osm_metadata = json.loads((DATA_ROOT / "osm_metadata.json").read_text(encoding="utf-8"))
    canopy_metadata = json.loads((DATA_ROOT / "canopy_metadata.json").read_text(encoding="utf-8"))
    _source("OpenStreetMap walking network and buildings", "https://www.openstreetmap.org/", "ODbL 1.0",
            "© OpenStreetMap contributors", f"{osm_metadata['walking_nodes']} walk-network nodes; {osm_metadata['building_footprints']} building footprints.",
            data_date=osm_metadata.get("fetched_at"))
    _source("Meta WRI canopy height", settings["canopy_index_url"], "CC BY 4.0",
            "Meta and World Resources Institute, Global Canopy Height Map v2",
            f"Acquisition window: {canopy_metadata['acquisition_window']}; tiles: {', '.join(canopy_metadata['tiles_used'])}; native public COGs resampled to 2 m grid.",
            data_date=canopy_metadata["acquisition_window"])
    _coverage("walking_network_nodes", osm_metadata["walking_nodes"], "OpenStreetMap walking graph node count")
    _coverage("walking_network_edges", osm_metadata["walking_edges"], "OpenStreetMap walking graph edge count")
    _coverage("building_footprints", osm_metadata["building_footprints"], "OpenStreetMap footprint count")
    _coverage("grid_nonzero_height_pct", float(height_metadata["surface_nonzero_fraction"] * 100),
              "Fraction with a non-zero surface height; includes building footprints and canopy raster.")
    _coverage("canopy_grid_nonzero_pct", float(height_metadata["canopy_nonzero_fraction"] * 100),
              "Fraction of 2 m grid with non-zero CHM v2 canopy height.")
    _coverage("building_height_default_pct", height_metadata["building_height_method_pct"]["default"],
              "Building footprints assigned the documented default because OSM height/levels tags were absent.")
    _coverage("building_height_tag_pct", height_metadata["building_height_method_pct"]["height_tag"],
              "Building footprints with a usable OSM height tag.")
    _coverage("building_levels_pct", height_metadata["building_height_method_pct"]["building_levels"],
              "Building footprints with usable OSM building:levels, multiplied by the configured floor height.")
    _coverage("canopy_tiles_used", len(canopy_metadata["tiles_used"]), "Public CHM v2 tiles used.")
    _coverage("canopy_grid_coverage_pct", canopy_metadata["canopy_coverage_fraction"] * 100,
              "Grid area covered by valid CHM pixels; zero is valid no-canopy data.")

    LOG.info("Fetching Open-Meteo live forecast")
    with pipeline_run("fetch_live_weather") as run:
        run["rows"] = fetch_live_weather()
    replay_day = None
    LOG.info("Selecting the latest available clear, hot May replay")
    with pipeline_run("select_summer_replay") as run:
        replay_day, run["rows"] = select_summer_replay()
    LOG.info("Creating fastest and shade-aware walking routes")
    with pipeline_run("build_routes") as run:
        run["rows"] = build_routes(reference_date=replay_day)
    with pipeline_run("calculate_live_route_hours") as run:
        run["rows"] = compute_summaries("live", _today())
    with pipeline_run("calculate_replay_route_hours") as run:
        run["rows"] = compute_summaries("summer_replay", replay_day)
    trip_count = len(load_routes()["routes"])
    _coverage("configured_trips", trip_count, "Editable origin/destination pairs in config/routes.yaml")
    _coverage("routes_created", trip_count * 2, "Fastest and shade-aware variant for each configured trip")
    LOG.info("Initialization complete; replay date is %s", replay_day)


def _today() -> date:
    return datetime.now(ZoneInfo(str(load_settings()["timezone"]))).date()


def refresh_live() -> None:
    LOG.info("Refreshing Open-Meteo forecast and live route summaries")
    with pipeline_run("fetch_live_weather") as run:
        run["rows"] = fetch_live_weather()
    with pipeline_run("calculate_live_route_hours") as run:
        run["rows"] = compute_summaries("live", _today())
    from shaderoute.routing_model import refresh_edge_hours
    with pipeline_run("calculate_interactive_edge_hours") as run:
        run["rows"] = refresh_edge_hours(_today())


def _initialized() -> bool:
    metadata_path = DATA_ROOT / "height_grid_metadata.json"
    if not (DATA_ROOT / "surface_height.tif").is_file() or not (DATA_ROOT / "walk.graphml").is_file() or not metadata_path.is_file():
        return False
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("model_version") != 1 or metadata.get("configuration_fingerprint") != configuration_fingerprint():
            return False
        with connect() as connection:
            routes = connection.execute("SELECT count(*) FROM routes").fetchone()[0]
            replay = connection.execute("SELECT 1 FROM sources WHERE name='Open-Meteo summer replay' AND data_date IS NOT NULL").fetchone()
            replay_rows = connection.execute("SELECT count(*) FROM route_hour_summary WHERE scenario='summer_replay'").fetchone()[0]
        return routes == len(load_routes()["routes"]) * 2 and replay is not None and replay_rows > 0
    except Exception:
        LOG.exception("Unable to verify initialization in Postgres")
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="ShadeRoute ingestion and shade-model worker")
    parser.add_argument("--once", action="store_true", help="initialize or refresh once, then exit")
    parser.add_argument("--refresh-only", action="store_true",
                        help="refresh an existing database with a matching model cache; never rebuild routes")
    parser.add_argument("--replay-only", action="store_true", help="recompute the cached summer replay without network access")
    parser.add_argument("--export-shadows", action="store_true", help="export replay shadow PNGs at 08:00, 12:00 and 16:00")
    args = parser.parse_args()
    if args.refresh_only:
        if args.once or args.replay_only or args.export_shadows:
            parser.error("--refresh-only cannot be combined with other execution modes")
        if not _initialized():
            raise RuntimeError("Hosted refresh requires the migrated database and matching model cache")
        refresh_live()
        return
    if args.replay_only or args.export_shadows:
        if not _initialized():
            raise RuntimeError("Replay is not initialized; complete the first ingestion while online")
        with connect() as connection:
            replay_day = connection.execute(
                "SELECT min(date) FROM route_hour_summary WHERE scenario='summer_replay'"
            ).fetchone()[0]
        if args.replay_only:
            with pipeline_run("calculate_replay_route_hours") as run:
                run["rows"] = compute_summaries("summer_replay", replay_day)
        if args.export_shadows:
            from shaderoute.evidence import export_shadow_images
            export_shadow_images(replay_day)
        return
    interval = int(load_settings()["weather_refresh_seconds"])
    initialized_now = False
    while not _initialized():
        try:
            initialize()
            initialized_now = True
        except Exception:
            LOG.exception("Initialization failed; will retry after the configured refresh interval")
            if args.once:
                raise
            time.sleep(interval)
    if args.once:
        if not initialized_now:
            refresh_live()
        return
    if initialized_now:
        time.sleep(interval)
    while True:
        try:
            if _initialized():
                refresh_live()
            else:
                initialize()
        except Exception:
            LOG.exception("Refresh or reinitialization failed; the prior verified data remains available")
        time.sleep(interval)


if __name__ == "__main__":
    main()
