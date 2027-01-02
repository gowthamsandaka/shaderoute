#!/usr/bin/env python3
"""Install and test the buildings-only cache using the verified existing model."""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
from time import perf_counter
from zoneinfo import ZoneInfo

import numpy as np
import psycopg
import rasterio

from migrate_neon import connection_details, read_settings
from shaderoute import config, height_grid, load_osm, routing_model

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    args = parser.parse_args()
    config.CONFIG_ROOT = ROOT / "config"
    for module in (config, height_grid, load_osm, routing_model):
        module.DATA_ROOT = args.model_dir
    settings = read_settings()
    details = connection_details(settings["NEON_DATABASE_URL"])
    routing_model.connect = lambda: psycopg.connect(**details)
    metadata = json.loads((args.model_dir / "height_grid_metadata.json").read_text())
    assert metadata["configuration_fingerprint"] == config.configuration_fingerprint(), "Model configuration differs"
    original_path = args.model_dir / "surface_height.tif"
    original_digest = hashlib.sha256(original_path.read_bytes()).hexdigest()
    started = perf_counter()
    grid_path, _ = height_grid.build_height_grid(include_canopy=False)
    with rasterio.open(original_path) as original, rasterio.open(grid_path) as buildings:
        assert original.transform == buildings.transform and original.shape == buildings.shape
        assert np.all(buildings.read(1) <= original.read(1)), "Buildings grid exceeds original model surface"
        print("Buildings-only grid:", buildings.shape, "resolution", buildings.res, flush=True)
    assert hashlib.sha256(original_path.read_bytes()).hexdigest() == original_digest
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    departure = datetime(today.year, today.month, today.day, 12, tzinfo=ZoneInfo("Asia/Kolkata"))
    pair = ("node-2270331348", "way-28085766", departure)
    paths_query = """SELECT v.variant,array_agg(p.edge_id ORDER BY p.ordinal)
        FROM (VALUES('fastest'::text),('shade'::text)) v(variant)
        CROSS JOIN LATERAL sr_path(%s,%s,%s,v.variant) p GROUP BY v.variant ORDER BY v.variant"""
    with psycopg.connect(**details) as connection:
        baseline_definition = connection.execute(
            "SELECT pg_get_functiondef('sr_summary(text,text,timestamptz)'::regprocedure)").fetchone()[0]
        baseline = connection.execute("SELECT * FROM sr_summary(%s,%s,%s) ORDER BY variant", pair).fetchall()
        baseline_paths = connection.execute(paths_query, pair).fetchall()
        print("Original noon summary:", baseline, flush=True)
        connection.execute((ROOT / "db/trees.sql").read_text())
    rows = routing_model.refresh_edge_hours(today, include_canopy=False, only_hour=(today, 12))
    print("Buildings-only cached edge rows written:", rows, flush=True)
    with psycopg.connect(**details) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        assert connection.execute(
            "SELECT pg_get_functiondef('sr_summary(text,text,timestamptz)'::regprocedure)").fetchone()[0] == baseline_definition
        contracts = connection.execute(
            """SELECT pg_get_function_result('sr_summary(text,text,timestamptz)'::regprocedure),
                      pg_get_function_result('sr_summary_nocanopy(text,text,timestamptz)'::regprocedure)""").fetchone()
        assert contracts[0] == contracts[1]
        print("Deployed signature: sr_summary_nocanopy(text,text,timestamptz) RETURNS", contracts[1], flush=True)
        assert connection.execute(paths_query, pair).fetchall() == baseline_paths
        with_trees = connection.execute("SELECT * FROM sr_summary(%s,%s,%s) ORDER BY variant", pair).fetchall()
        without_trees = connection.execute("SELECT * FROM sr_summary_nocanopy(%s,%s,%s) ORDER BY variant", pair).fetchall()
        assert len(with_trees) == len(without_trees) == 2
        for tree, no_tree in zip(with_trees, without_trees):
            assert tree[0] == no_tree[0] and tree[1] == no_tree[1]
            assert no_tree[2] >= tree[2]
            assert tree[4:8] == no_tree[4:8]
            print(f"{tree[0]} | walk {tree[1]:.9f} / {no_tree[1]:.9f} min | "
                  f"sun with trees {tree[2]:.9f} / without {no_tree[2]:.9f} min", flush=True)
        print("PASS identical output contract, walking and weather; no rerouting; sr_summary definition unchanged", flush=True)
        print("Unchanged original path edge sequences:", [(v, len(edges)) for v, edges in baseline_paths], flush=True)
        print("No-canopy refresh repeated (cache reuse):",
              routing_model.refresh_edge_hours(today, include_canopy=False, only_hour=(today, 12)), flush=True)
    print(f"Step 1 elapsed: {perf_counter() - started:.2f} seconds", flush=True)


if __name__ == "__main__":
    main()
