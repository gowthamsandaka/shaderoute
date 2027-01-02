#!/usr/bin/env python3
"""Generate real monthly graph shade, measuring each date before proceeding."""
import argparse
import json
import logging
from datetime import date, datetime
from pathlib import Path
from time import perf_counter
from zoneinfo import ZoneInfo

import psycopg

from migrate_neon import connection_details, read_settings
from shaderoute import config, routing_model

ROOT = Path(__file__).resolve().parents[1]


def storage(connection, day):
    return {
        "database_bytes": connection.execute("SELECT pg_database_size(current_database())").fetchone()[0],
        "model_table_bytes": connection.execute(
            """SELECT pg_total_relation_size('routing_edge_hours')
                     +pg_total_relation_size('routing_shadow_tiles')""").fetchone()[0],
        "date_rows": connection.execute(
            "SELECT count(*) FROM routing_edge_hours WHERE date=%s", (day,)).fetchone()[0],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", type=int, action="append", required=True)
    parser.add_argument("--model-dir", type=Path, default=ROOT / "data/trees-model")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if any(not 1 <= month <= 12 for month in args.month):
        raise ValueError("Months must be between 1 and 12")
    config.CONFIG_ROOT = ROOT / "config"
    routing_model.DATA_ROOT = args.model_dir
    metadata = json.loads((args.model_dir / "height_grid_metadata.json").read_text())
    if metadata["configuration_fingerprint"] != config.configuration_fingerprint():
        raise ValueError("Verified model configuration differs from the current pipeline")
    details = connection_details(read_settings()["NEON_DATABASE_URL"])
    routing_model.connect = lambda: psycopg.connect(**details)
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    report = []
    for month in args.month:
        day = date(today.year, month, 21)
        with psycopg.connect(**details) as connection:
            before = storage(connection, day)
            expected_edges = connection.execute("SELECT count(*) FROM routing_edges").fetchone()[0]
        started = perf_counter()
        count = routing_model.refresh_edge_hours(today, include_canopy=True, calendar_day=day)
        print(f"{day}: {count} model edge rows written in {perf_counter()-started:.2f}s", flush=True)
        with psycopg.connect(**details) as connection:
            after = storage(connection, day)
            actual_hours = connection.execute(
                "SELECT hour_local,count(*) FROM routing_edge_hours WHERE date=%s GROUP BY hour_local ORDER BY hour_local",
                (day,)).fetchall()
        result = {
            "date": str(day), "seconds": perf_counter()-started,
            "before": before, "after": after,
            "rows_added": after["date_rows"]-before["date_rows"],
            "database_growth_bytes": after["database_bytes"]-before["database_bytes"],
            "model_table_growth_bytes": after["model_table_bytes"]-before["model_table_bytes"],
            "actual_hours": actual_hours,
        }
        report.append(result)
        args.report.write_text(json.dumps(report, indent=2)+"\n")
        print("DATE RESULT:", json.dumps(result), flush=True)
        if result["seconds"] > 600 or max(
            result["database_growth_bytes"], result["model_table_growth_bytes"],
        ) > 50*1024*1024:
            raise RuntimeError("Monthly date exceeded the 10-minute / 50-MiB benchmark limit; stopped")
        if actual_hours != [(hour, expected_edges) for hour in range(6, 19)]:
            raise RuntimeError("Monthly date is incomplete; stopped")


if __name__ == "__main__":
    main()
