#!/usr/bin/env python3
"""Real Neon checks, route test table and deterministic dropdown defaults."""
import csv
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg

from migrate_neon import connection_details, read_settings

ROOT = Path(__file__).resolve().parents[1]
settings = read_settings()
details = connection_details(settings["NEON_DATABASE_URL"])
today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
with psycopg.connect(**details) as connection:
    connection.execute("SET TRANSACTION READ ONLY")
    places = connection.execute("SELECT id,name,category,node_id,snap_m FROM routing_places ORDER BY name,id").fetchall()
    assert len(places) >= 20 and len({p[3] for p in places}) == len(places)
    assert max(p[4] for p in places) <= 150
    assert connection.execute("SELECT extversion FROM pg_extension WHERE extname='pgrouting'").fetchone()
    rows = []
    for i in range(10):
        origin, destination = places[i], places[-1-i]
        for hour in (8, 12, 16):
            departure = datetime.combine(today, datetime.min.time(), ZoneInfo("Asia/Kolkata")).replace(hour=hour)
            started = time.monotonic()
            data = connection.execute("SELECT * FROM sr_summary(%s,%s,%s)", (origin[0], destination[0], departure)).fetchall()
            summaries = {r[0]: r for r in data}
            fast, shade = summaries["fastest"], summaries["shade"]
            assert fast[1] > 0 and shade[1] >= fast[1] - 0.0001
            assert 0 <= shade[2] <= fast[2] + 0.0001
            assert all(0 <= r[3] <= 100 for r in data)
            payload = connection.execute("SELECT sr_payload(%s,%s,%s)", (origin[0], destination[0], departure)).fetchone()[0]
            for route in payload["routes"]:
                points = route["points"]
                assert all(0 <= b[2] - a[2] <= 5.00001 for a, b in zip(points, points[1:]))
                exposed = sum((b[2] - a[2]) * (1 - a[3]) / 80 for a, b in zip(points, points[1:]))
                assert abs(exposed - summaries[route["variant"]][2]) < 0.0001
            shadow = connection.execute("SELECT sr_shadow_payload(%s,%s,%s)", (origin[0], destination[0], departure)).fetchone()[0]
            assert [f["hour"] for f in shadow["frames"]] == [8, 12, 16]
            assert all(len(f["bits"]) == f["width"] * f["height"] for f in shadow["frames"])
            rows.append([origin[1], destination[1], f"{hour:02}:00",
                         round(fast[1], 2), round(shade[1], 2), round(fast[2], 2), round(shade[2], 2),
                         round(shade[3], 2), round(time.monotonic() - started, 3), "PASS"])
    for pair in ((places[0][0], places[0][0]), ("invalid-landmark", places[1][0])):
        try:
            with connection.transaction():
                connection.execute("SELECT * FROM sr_summary(%s,%s,now())", pair).fetchall()
        except psycopg.errors.RaiseException:
            pass
        else:
            raise AssertionError("Invalid/same-place input was accepted")
    size = connection.execute("SELECT pg_database_size(current_database())").fetchone()[0]
    shadow_counts = connection.execute("SELECT count(*) FROM routing_shadow_tiles").fetchone()[0]
    print("PASS 30 route/time cases; invalid/same endpoint rejected; DB bytes", size, "shadow tiles", shadow_counts)
    origin = next((p for p in places if "panagal" in p[1].lower()), places[0])
    destination = next((p for p in places if "valluvar" in p[1].lower()),
                       next((p for p in places if "natesan" in p[1].lower()), places[-1]))
    defaults = origin, destination
    tomorrow = datetime.combine(today + timedelta(days=1), datetime.min.time(), ZoneInfo("Asia/Kolkata")).replace(hour=12)
    assert len(connection.execute("SELECT * FROM sr_summary(%s,%s,%s)",
                                  (origin[0], destination[0], tomorrow)).fetchall()) == 2
    shadow = connection.execute("SELECT sr_shadow_payload(%s,%s,%s)",
                                (origin[0], destination[0], tomorrow)).fetchone()[0]
    assert len({frame["bits"] for frame in shadow["frames"]}) == 3
    dates = connection.execute("SELECT date,count(*) FROM routing_edge_hours GROUP BY date ORDER BY date").fetchall()
    assert [day for day, _ in dates] == [today + timedelta(days=n) for n in (-2, -1, 0, 1)]
    edge_count = connection.execute("SELECT count(*) FROM routing_edges").fetchone()[0]
    assert all(count == edge_count * 24 for _, count in dates)
    print("PASS four bounded model dates; tomorrow routes ready; three distinct real shadow masks; DB bytes", size)
with (ROOT / "docs/interactive-route-tests.csv").open("w", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["Start", "End", "IST", "Fast walk min", "Shade walk min", "Fast sun min",
                     "Shade sun min", "Shade percent", "SQL seconds incl payload and shadows", "Result"])
    writer.writerows(rows)
path = ROOT / "grafana/dashboards/shaderoute-interactive.json"
dashboard = json.loads(path.read_text())
for variable, place in zip(dashboard["templating"]["list"], defaults):
    variable["current"] = {"text": place[1] + " · " + place[2], "value": place[0]}
path.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n")
print("PASS source defaults:", defaults[0][1], "to", defaults[1][1])
