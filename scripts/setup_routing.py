#!/usr/bin/env python3
"""Run once in the existing worker image with the model cache and /project mounted."""

import os
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

import psycopg

from migrate_neon import connection_details, read_settings
from shaderoute.routing_model import ingest_graph, refresh_edge_hours

root = Path(__file__).resolve().parents[1]
settings = read_settings()
if settings.get("GRAFANA_CLOUD_URL") != "https://gowthamb1711.grafana.net":
    raise RuntimeError("Refusing routing setup outside the personal stack")
details = connection_details(settings["NEON_DATABASE_URL"])
with psycopg.connect(**details) as connection:
    connection.execute((root / "db/routing.sql").read_text())
for key, value in details.items():
    name = {"dbname": "NAME", "host": "HOST", "port": "PORT", "user": "USER",
            "password": "PASSWORD", "sslmode": "SSLMODE"}.get(key)
    if name:
        os.environ[f"DB_{name}"] = str(value)
with psycopg.connect(**details) as connection:
    existing = connection.execute("SELECT count(*) FROM routing_edges").fetchone()[0]
if not existing:
    print("ROUTING_GRAPH", ingest_graph())
else:
    print("ROUTING_GRAPH already initialized:", existing, "edges")
print("ROUTING_HOURS", refresh_edge_hours(datetime.now(ZoneInfo("Asia/Kolkata")).date()))
