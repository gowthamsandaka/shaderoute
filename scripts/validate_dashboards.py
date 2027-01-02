#!/usr/bin/env python3
"""Validate source dashboards and actual reader-role SQL; run from the WSL project.

    python3 scripts/validate_dashboards.py
    python3 scripts/validate_dashboards.py --grafana-url http://localhost:3300
    python3 scripts/validate_dashboards.py --cloud
    python3 scripts/validate_dashboards.py --cloud-only
    python3 scripts/validate_dashboards.py --cloud-readback-dir /path/to/saved/readbacks

Uses only the Python standard library and the existing Compose PostgreSQL container.
Local credentials stay inside the PostgreSQL container. File-based Cloud
comparisons make no network requests. Explicit --cloud validation sends only
dashboard queries to the personal stack, using its service token from ignored .env.
"""

import argparse
import copy
import itertools
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
DATASOURCE = {"type": "grafana-postgresql-datasource", "uid": "fg90un5lo1iiof"}
COLORS = {"0": "#FF9830", "1": "#5794F2"}
CHART_FIELDS = (
    "Fastest · sun minutes",
    "Shade · sun minutes",
    "Fastest · hot sun minutes",
    "Shade · hot sun minutes",
)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def canonical_dashboard(dashboard):
    """Ignore only server-managed root identity; keep panels, queries and rendering exact."""
    result = copy.deepcopy(dashboard)
    for key in ("id", "uid", "version"):
        result.pop(key, None)
    return result


def difference_paths(expected, actual, path=""):
    if isinstance(expected, dict) and isinstance(actual, dict):
        result = []
        for key in sorted(expected.keys() | actual.keys()):
            current = f"{path}/{key}"
            if key not in expected or key not in actual:
                result.append(current)
            else:
                result.extend(difference_paths(expected[key], actual[key], current))
        return result
    if isinstance(expected, list) and isinstance(actual, list):
        result = [f"{path}/length"] if len(expected) != len(actual) else []
        for index, (left, right) in enumerate(zip(expected, actual)):
            result.extend(difference_paths(left, right, f"{path}/{index}"))
        return result
    return [path] if expected != actual else []


def require_parity(source, actual, label):
    differences = difference_paths(canonical_dashboard(source), canonical_dashboard(actual))
    require(not differences, f"{label}: meaningful source differences: {', '.join(differences[:20])}")


def validate_canonicalization(dashboard):
    expected = canonical_dashboard(dashboard)
    serialized = copy.deepcopy(dashboard)
    serialized.pop("uid", None)
    serialized.pop("id", None)
    serialized["version"] = 987
    require(canonical_dashboard(serialized) == expected,
            "Canonicalization rejects equivalent server identity")
    query_change = copy.deepcopy(dashboard)
    next(p for p in query_change["panels"] if p.get("targets"))["targets"][0]["rawSql"] += " LIMIT 1"
    color_change = copy.deepcopy(dashboard)
    shade = next(p for p in color_change["panels"] if p["type"] == "geomap")
    shade["fieldConfig"]["overrides"][0]["properties"][1]["value"][0]["options"]["0"]["color"] = "#5794F2"
    datasource_change = copy.deepcopy(dashboard)
    next(p for p in datasource_change["panels"] if p.get("targets"))["datasource"]["uid"] = "wrong-uid"
    threshold_change = copy.deepcopy(dashboard)
    next(p for p in threshold_change["panels"] if
         "thresholds" in p.get("fieldConfig", {}).get("defaults", {}))[
             "fieldConfig"]["defaults"]["thresholds"]["steps"][1]["value"] = 999
    renderer_change = copy.deepcopy(dashboard)
    next(p for p in renderer_change["panels"] if p["id"] == 1)[
        "options"]["reduceOptions"]["fields"] = ""
    for changed in (query_change, color_change, datasource_change, threshold_change, renderer_change):
        require(canonical_dashboard(changed) != expected,
                "Canonicalization hides a meaningful query/color/datasource/threshold/renderer change")
    print("PASS canonicalization: identity-only; query/color/UID/threshold/renderer drift rejected")


def verify_cloud_files(dashboards, directory):
    for dashboard in dashboards:
        path = directory / f"{dashboard['uid']}-cloud-readback.json"
        resource = json.loads(path.read_text())
        require(resource.get("kind") == "Dashboard"
                and resource.get("apiVersion") == "dashboard.grafana.app/v1beta1",
                f"{path.name}: not a saved Grafana dashboard resource")
        require(resource.get("metadata", {}).get("name") == dashboard["uid"],
                f"{path.name}: resource name does not match source UID")
        require_parity(dashboard, resource["spec"], path.name)
        print(f"PASS saved Cloud readback: {dashboard['uid']} (no meaningful differences)")


def sql_rows(queries):
    statements = ["BEGIN TRANSACTION READ ONLY;"]
    for query in queries:
        query = query.strip().rstrip(";")
        statements.append(
            "SELECT coalesce(json_agg(row_to_json(result)), '[]'::json)"
            f" FROM ({query}) AS result;"
        )
    statements.append("ROLLBACK;")
    completed = subprocess.run(
        [
            "docker", "compose", "exec", "-T", "postgres", "sh", "-c",
            'PGPASSWORD="$GRAFANA_DB_PASSWORD" psql -h 127.0.0.1'
            ' -U shaderoute_reader -d "$POSTGRES_DB"'
            " -X -q -A -t -v ON_ERROR_STOP=1",
        ],
        cwd=ROOT,
        input="\n".join(statements) + "\n",
        text=True,
        capture_output=True,
        check=False,
        timeout=240,
    )
    require(completed.returncode == 0, f"Reader SQL failed:\n{completed.stderr}")
    results = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
    require(len(results) == len(queries), "Unexpected psql result count")
    return results


def interpolate(sql, scenario, trip, hour):
    values = {"scenario": scenario, "trip": trip, "departure_hour": str(hour)}
    for key, value in values.items():
        sql = sql.replace("${" + key + ":sqlstring}", "'" + value.replace("'", "''") + "'")
        sql = sql.replace("${" + key + "}", value)
        sql = sql.replace("$" + key, value)
    require("$" not in sql, f"Unresolved Grafana variable in SQL: {sql}")
    return sql


def validate_shape(dashboard):
    uid = dashboard["uid"]
    require(dashboard["timezone"] == "Asia/Kolkata", f"{uid}: wrong timezone")
    require(dashboard.get("refresh") in ("1h", "", False), f"{uid}: excessive refresh")
    if uid in ("shaderoute-public", "shaderoute-same-walk"):
        require(dashboard.get("refresh") == "", "Public auto-refresh must be OFF")
    panels = dashboard["panels"]
    ids = [panel["id"] for panel in panels]
    require(len(ids) == len(set(ids)), f"{uid}: duplicate panel IDs")
    allowed = {"stat", "table", "barchart", "bargauge", "timeseries", "piechart", "geomap", "text"}
    for panel in panels:
        label = f"{uid}/{panel['id']}"
        require(panel["type"] in allowed, f"{label}: unsupported/custom plugin")
        require(panel["gridPos"]["w"] <= 24, f"{label}: invalid layout")
        if panel["type"] == "text":
            require(panel["options"]["content"].strip(), f"{label}: empty text")
        else:
            require(panel["datasource"] == DATASOURCE, f"{label}: wrong datasource")
            require(panel.get("targets"), f"{label}: no query")
        for target in panel.get("targets", []):
            require(target["datasource"] == DATASOURCE, f"{label}: wrong target datasource")
            sql = target["rawSql"]
            require(not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|GRANT)\b", sql, re.I),
                    f"{label}: non-read-only SQL")
            require("$__" not in sql, f"{label}: time macros would exclude replay")
        if panel["type"] == "geomap":
            options = panel["options"]
            basemap_type = options["basemap"]["type"]
            allowed_basemaps = {
                "shaderoute-public": ("carto", "esri-xyz"),
                "shaderoute-same-walk": ("osm-standard", "esri-xyz"),
            }
            require(basemap_type in allowed_basemaps.get(uid, ("osm-standard",)),
                    f"{label}: unexpected basemap")
            if uid == "shaderoute-public" and basemap_type == "carto":
                require(options["basemap"]["config"] == {"theme": "light", "showLabels": False},
                        f"{label}: public basemap must omit POI labels")
                require(len(options["layers"]) == 4
                        and {layer["filterData"]["options"] for layer in options["layers"]} == {"A", "B", "C", "D"},
                        f"{label}: four independently identified walk layers required")
                require("© OpenStreetMap contributors" in options["layers"][0]["name"],
                        f"{label}: map credit is hidden behind the collapsed attribution control")
            if uid == "shaderoute-public" and basemap_type == "esri-xyz":
                require(options["basemap"]["config"].get("server") == "world-imagery",
                        f"{label}: satellite basemap is not Esri World Imagery")
            require(options["controls"]["showAttribution"], f"{label}: hidden attribution")
            require(options["view"]["id"] == "fit", f"{label}: does not fit selected routes")
            layer = options["layers"][0]
            require(layer["location"] == {
                "mode": "coords", "latitude": "latitude", "longitude": "longitude"
            }, f"{label}: incorrect location fields")
            if basemap_type == "carto":
                require(layer["config"]["style"]["color"]["field"] == "shaded",
                        f"{label}: map color does not select shaded field")
                overrides = panel["fieldConfig"]["overrides"]
                shade = next(o for o in overrides if o["matcher"] == {
                    "id": "byName", "options": "shaded"
                })
                props = {p["id"]: p["value"] for p in shade["properties"]}
                require(props["color"]["mode"] == "fixed", f"{label}: map color must be fixed")
                require(props["thresholds"] == {
                    "mode": "absolute",
                    "steps": [{"color": COLORS["0"]}, {"color": COLORS["1"], "value": 1}],
                }, f"{label}: map legend uses unrelated default thresholds instead of shade 0/1")
                mapping = props["mappings"][0]
                require(mapping["type"] == "value", f"{label}: not a numeric value mapping")
                for value, color in COLORS.items():
                    require(mapping["options"][value]["color"] == color,
                            f"{label}: incorrect shade/sun color")
        if panel["type"] == "barchart" and uid == "shaderoute-same-walk":
            require(all(target["format"] == "table" for target in panel["targets"]),
                    f"{label}: categorical story chart must use stored rows")
            require(not panel["fieldConfig"]["defaults"].get("custom", {}).get("hideFrom", {}).get("viz"),
                    f"{label}: story series are hidden")
            if panel["id"] in (9, 10, 21):
                require(panel["options"]["xField"] == "5 m sample",
                        f"{label}: segment ribbon must use the stored route sample index")
                require("point_shade" in panel["targets"][0]["rawSql"]
                        and "LIMIT 600" in panel["targets"][0]["rawSql"],
                        f"{label}: ribbon must stay bounded to the stored point-shade samples")
                expected_fields = (
                    {"Shade", "Direct sun"} if panel["id"] in (9, 10)
                    else {"Shade", "Direct sun", "01 · Exposed stretch"}
                )
                require(all(field in panel["targets"][0]["rawSql"] for field in expected_fields),
                        f"{label}: shade ribbon fields do not match model states")
            else:
                require(panel["id"] == 16 and panel["options"]["xField"] == "Departure (IST)",
                        f"{label}: unexpected story bar chart")
                require(panel["options"].get("xTickLabelSpacing", 0) >= 20
                        and panel["options"].get("xTickLabelMaxLength", 0) >= 5,
                        f"{label}: hourly labels overlap or truncate on mobile")
                require({"Departure (IST)", "Fastest · sun minutes", "Shade · sun minutes"} ==
                        set(re.findall(r'AS "([^"]+)"', panel["targets"][0]["rawSql"])),
                        f"{label}: hourly chart must have exactly the two direct-sun series")
        elif panel["type"] == "barchart":
            require(panel["options"]["xField"] == "Departure (IST)", f"{label}: no hour axis")
            require(45 <= abs(panel["options"].get("xTickLabelRotation", 0)) <= 90
                    and panel["options"].get("xTickLabelSpacing", 0) >= (20 if uid == "shaderoute-public" else 100)
                    and panel["options"].get("xTickLabelMaxLength", 0) >= 5,
                    f"{label}: hourly labels overlap or truncate on narrow mobile charts")
            require(all(target["format"] == "table" for target in panel["targets"]),
                    f"{label}: categorical replay hero must not use time-series frames")
            require(not panel["fieldConfig"]["defaults"].get("custom", {}).get("hideFrom", {}).get("viz"),
                    f"{label}: hero series are hidden")
            if panel["id"] != 34:
                for field in (CHART_FIELDS[:2] if uid == "shaderoute-public" else CHART_FIELDS):
                    require(field in panel["targets"][0]["rawSql"], f"{label}: missing {field}")
            for override in panel["fieldConfig"]["overrides"]:
                require(not any(prop["id"] == "custom.hideFrom" and prop["value"].get("viz")
                                for prop in override["properties"]),
                        f"{label}: hero field is hidden from visualization")
    if uid == "shaderoute-main":
        variables = dashboard["templating"]["list"]
        require([v["name"] for v in variables] == ["scenario", "trip", "departure_hour"],
                "Main variables missing or out of order")
        require(variables[0]["query"] == "Live forecast : live,Summer replay : summer_replay",
                "Scenario labels/values do not match")
        require(variables[1]["type"] == "query", "Trip must come from database")
        require(variables[2]["query"] == ",".join(f"{h:02d}" for h in range(6, 19)),
                "Departure hours must cover 06–18")
    if uid == "shaderoute-public":
        require(dashboard["templating"]["list"] == [], "Public dashboard has variables")
        for panel in panels:
            for target in panel.get("targets", []):
                require("$" not in target["rawSql"], "Public dashboard has variable SQL")
                if "route_hour_summary" in target["rawSql"] or "point_shade" in target["rawSql"]:
                    require("2026-05-21" in target["rawSql"], "Public replay is not fixed")
    if uid == "shaderoute-same-walk":
        for index, panel in enumerate(panels):
            a = panel["gridPos"]
            for other in panels[index + 1:]:
                b = other["gridPos"]
                require(not (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
                             and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]),
                        f"Story layout overlaps panels {panel['id']} and {other['id']}")
        require(dashboard["templating"]["list"] == [], "Story dashboard must not depend on public variables")
        require(dashboard["refresh"] == "" and dashboard.get("style") == "dark",
                "Story dashboard must be dark and have auto-refresh disabled")
        required_titles = (
            "01 / THE CHOICE", "02 / WALK REPLAY", "03 / SHADOW CLOCK",
            "04 / THE STREET", "05 / HOW WE KNOW",
        )
        title_panels = {panel["title"]: panel for panel in panels}
        require(all(title in title_panels for title in required_titles),
                "Story dashboard is missing a chapter heading")
        chapter_y = [title_panels[title]["gridPos"]["y"] for title in required_titles]
        require(chapter_y == sorted(chapter_y), "Story chapters are out of order")
        require(sum(panel["type"] == "geomap" and
                    panel["options"]["basemap"]["type"] == "esri-xyz" for panel in panels) == 2,
                "Hero and exposed-stretch maps must use the tested satellite basemap")
        require(any(panel["id"] == 20 and panel["type"] == "stat" for panel in panels),
                "Computed exposed-stretch callout is missing")
        hero_map = next(panel for panel in panels if panel["id"] == 5)
        endpoint_layers = [layer for layer in hero_map["options"]["layers"]
                           if layer["filterData"]["options"] in ("C", "D")]
        require(len(endpoint_layers) == 2
                and all(layer["config"]["style"]["text"] == {"field": "endpoint"}
                        and layer["config"]["showLegend"] for layer in endpoint_layers),
                "Hero route map is missing data-backed start/finish labels")
        midpoint = next(panel for panel in panels if panel["id"] == 19)
        require(midpoint["options"]["layers"][1]["config"]["style"]["text"] == {"field": "label"}
                and midpoint["options"]["layers"][1]["config"]["showLegend"]
                and "AS label" in midpoint["targets"][1]["rawSql"],
                "Exposed-stretch pin is missing its data-backed 01 label")


def validate_stat_renderer(panel, row):
    if any(isinstance(value, str) for value in row.values()):
        options = panel["options"]
        reducer = options["reduceOptions"]
        require(reducer.get("fields") == "/.*/",
                f"Panel {panel['id']}: string stat excludes string fields; use /.*/ instead of numeric-only default")
        require(reducer.get("calcs") == ["lastNotNull"] and reducer.get("values") is False,
                f"Panel {panel['id']}: string stat must reduce with lastNotNull")
        require(options.get("textMode") == "value" and options.get("graphMode") == "none",
                f"Panel {panel['id']}: recommendation must render its text value without a numeric graph")


def validate_stat_regression(dashboard):
    panel = next(p for p in dashboard["panels"] if p["id"] == 1)
    row = {"Best route": "Shade-preferring"}
    validate_stat_renderer(panel, row)
    for broken in ("fields", "calcs", "textMode"):
        fixture = copy.deepcopy(panel)
        if broken == "textMode":
            fixture["options"]["textMode"] = "name"
        else:
            fixture["options"]["reduceOptions"][broken] = "" if broken == "fields" else ["mean"]
        try:
            validate_stat_renderer(fixture, row)
        except AssertionError:
            continue
        raise AssertionError(f"String-stat renderer guard accepts broken {broken}")
    print("PASS string-stat regression: numeric-only selection, numeric reducer and label-only text rejected")


def validate_mobile_regression(dashboard):
    for option, value in (("xTickLabelRotation", 0), ("xTickLabelSpacing", 0),
                          ("xTickLabelMaxLength", 4), ("mapCredit", "")):
        fixture = copy.deepcopy(dashboard)
        if option == "mapCredit":
            next(p for p in fixture["panels"] if p["type"] == "geomap")[
                "options"]["layers"][0]["name"] = value
        else:
            next(p for p in fixture["panels"] if p["type"] == "barchart")["options"][option] = value
        try:
            validate_shape(fixture)
        except AssertionError:
            continue
        raise AssertionError(f"Mobile renderer guard accepts broken {option}")
    print("PASS mobile regression: overlapping/truncated ticks and hidden map credit rejected")


def validate_story_rows(panel, rows):
    label = f"shaderoute-same-walk/panel {panel['id']} ({panel['title']})"
    require(rows, f"Empty story panel: {label}")
    if panel["type"] == "stat":
        require(all(value is not None for value in rows[0].values()), f"Null story stat: {label}")
        validate_stat_renderer(panel, rows[0])
        if panel["id"] in (2, 3, 4, 7, 8):
            expected = {2: 4.7, 3: 0.6, 4: 47.7, 7: 11.3, 8: 6.6}[panel["id"]]
            actual = float(next(iter(rows[0].values())))
            require(round(actual, 1) == expected, f"Unexpected stored noon metric: {label} = {actual}")
        if panel["id"] == 20:
            require("Exposed stretch" in rows[0]
                    and re.fullmatch(r"\d+ m · samples \d+–\d+", rows[0]["Exposed stretch"]),
                    f"Computed exposed-stretch callout is malformed: {label}")
        if panel["id"] == 29:
            value = float(next(iter(rows[0].values())))
            require(98.7 <= value <= 98.9, f"Estimated-height percentage is not the measured coverage: {label}")
    elif panel["type"] == "barchart":
        if panel["id"] == 16:
            expected = {"Departure (IST)", "Fastest · sun minutes", "Shade · sun minutes"}
            require(len(rows) == 13 and all(set(row) == expected for row in rows),
                    f"Departure chart must have 13 hours and exactly two series: {label}")
            require([row["Departure (IST)"] for row in rows] == [f"{hour:02d}:00" for hour in range(6, 19)],
                    f"Departure chart hours are incomplete or unsorted: {label}")
            noon = next(row for row in rows if row["Departure (IST)"] == "12:00")
            require(round(float(noon["Fastest · sun minutes"]), 1) == 11.3
                    and round(float(noon["Shade · sun minutes"]), 1) == 6.6,
                    f"Noon marker data does not match the stored noon scenario: {label}")
        else:
            expected = ({"5 m sample", "Shade", "Direct sun"} if panel["id"] in (9, 10)
                        else {"5 m sample", "Shade", "Direct sun", "01 · Exposed stretch"})
            require(all(set(row) == expected for row in rows), f"Unexpected ribbon fields: {label}")
            samples = [int(row["5 m sample"]) for row in rows]
            require(samples == sorted(set(samples)), f"Ribbon samples are not unique and ordered: {label}")
            for row in rows:
                shade = int(row["Shade"])
                sun = int(row["Direct sun"])
                require(shade in (0, 1) and sun in (0, 1) and shade + sun == 1,
                        f"Ribbon sample does not have exactly one modeled state: {label}")
                if "01 · Exposed stretch" in row:
                    require(int(row["01 · Exposed stretch"]) in (0, 1)
                            and (not int(row["01 · Exposed stretch"]) or sun == 1),
                            f"Exposed highlight includes a shaded sample: {label}")
    elif panel["type"] == "table" and panel["id"] == 17:
        require(len(rows) == 2 and {row["Window"] for row in rows} == {"Best window", "Most direct sun"},
                f"Practical recommendation must show best and worst: {label}")
        for row in rows:
            hour = int(row["Departure"].split(":")[0])
            require(8 <= hour <= 17, f"Recommendation includes an impractical hour: {label}")
        best = next(row for row in rows if row["Window"] == "Best window")
        worst = next(row for row in rows if row["Window"] == "Most direct sun")
        require(float(best["Sun minutes"]) <= float(worst["Sun minutes"]),
                f"Best exposure exceeds worst exposure: {label}")
    elif panel["type"] == "table" and panel["id"] == 23:
        require(len(rows) == 3, f"Expected the three other configured walks: {label}")
        require(any(row["Decision"] == "No detour needed" for row in rows),
                f"Sub-minute savings must say No detour needed: {label}")
    elif panel["type"] == "table" and panel["id"] == 34:
        require(len(rows) == 4 and len({row["Journey"] for row in rows}) == 4,
                f"Today must identify all four configured journeys once: {label}")
        for row in rows:
            if row["Departure"].startswith("Unavailable"):
                require(row["Detour decision"] == "Not evaluated"
                        and row["Sun saved min"] is None and row["Extra walk min"] is None,
                        f"Missing live model must not invent a result: {label}")
            else:
                hour = int(row["Departure"].split(":")[0])
                require(8 <= hour <= 17, f"Live departure is outside practical hours: {label}")
                require(row["Sun saved min"] is not None and row["Extra walk min"] is not None,
                        f"Live departure has incomplete model metrics: {label}")
    elif panel["type"] == "geomap":
        for row in rows:
            if "latitude" in row and "longitude" in row:
                require(isinstance(row["latitude"], (int, float))
                        and isinstance(row["longitude"], (int, float))
                        and 12 < row["latitude"] < 14 and 79 < row["longitude"] < 82,
                        f"Map point is not a Chennai coordinate: {label}")
            if panel["id"] == 5 and "endpoint" in row:
                require(row["endpoint"] in ("Panagal Park", "Valluvar Kottam"),
                        f"Hero map endpoint label is not data-backed: {label}")
            if panel["id"] == 19 and "label" in row:
                require(row["label"] == "01", f"Exposed-stretch pin label is incorrect: {label}")
            if panel["id"] in (13, 14, 15) and "shaded" in row:
                require(row["shaded"] in (0, 1) and row.get("variant") in ("fastest", "shade"),
                        f"Shadow clock is missing a real route state: {label}")
        if panel["id"] in (13, 14, 15):
            require(len(rows) == 16 and {row["variant"] for row in rows} == {"shade"},
                    f"Shadow clock must show only the same stored 5 m exposed segment: {label}")
            require([row["sample"] for row in rows] == list(range(16, 32)),
                    f"Shadow clock segment does not match the noon-computed exposed run: {label}")


def validate_rows(panel, rows, context):
    if context.startswith("shaderoute-same-walk"):
        validate_story_rows(panel, rows)
        return
    label = f"{context}, panel {panel['id']} ({panel['title']})"
    require(rows, f"Empty required panel: {label}")
    if panel["type"] == "stat":
        require(all(v is not None for v in rows[0].values()), f"Null decision stat: {label}")
        validate_stat_renderer(panel, rows[0])
    if panel["type"] == "barchart":
        if panel["id"] == 34:
            require(all(set(row) == {"Departure (IST)", "Shade %", "Direct sun %"} for row in rows),
                    f"Shadow clock must use shade/direct percentages: {label}")
        else:
            fields = CHART_FIELDS if CHART_FIELDS[2] in panel["targets"][0]["rawSql"] else CHART_FIELDS[:2]
            require(all(set(row) == {"Departure (IST)", *fields} for row in rows),
                    f"Hero must use categorical hours, not archived timestamp fields: {label}")
            require(len(rows) == 13, f"Expected 13 departure hours: {label}")
            require([r["Departure (IST)"] for r in rows] == [f"{h:02d}:00" for h in range(6, 19)],
                    f"Missing/unsorted departure hours: {label}")
            for row in rows:
                require(all(isinstance(row[f], (int, float)) for f in fields),
                        f"Missing variant/metric: {label}")
                if len(fields) == 4:
                    require(row[CHART_FIELDS[2]] <= row[CHART_FIELDS[0]] + 0.01
                            and row[CHART_FIELDS[3]] <= row[CHART_FIELDS[1]] + 0.01,
                            f"Hot sun exceeds direct sun: {label}")
    if "Best (IST)" in rows[0]:
        require(len(rows) == 4, f"Expected four practical walking decisions: {label}")
        for row in rows:
            require(all(8 <= int(row[field].split(":")[0]) <= 17
                        for field in ("Best (IST)", "Avoid (IST)")),
                    f"Practical recommendation includes twilight hours: {label}")
            require(row["Best sun min"] <= row["Avoid sun min"],
                    f"Best exposure exceeds worst exposure: {label}")
    if panel["type"] == "geomap" and panel["id"] == 20:
        require({r["variant"] for r in rows} == {"fastest", "shade"},
                f"Map does not contain both variants: {label}")
        for row in rows:
            require(type(row["shaded"]) is int and row["shaded"] in (0, 1),
                    f"Map shade is not numeric 0/1: {label}")
            require(isinstance(row["latitude"], (int, float))
                    and isinstance(row["longitude"], (int, float)),
                    f"Map coordinates are not numeric: {label}")
            require(12 < row["latitude"] < 14 and 79 < row["longitude"] < 82,
                    f"Map point outside Chennai: {label}")
            require(row["shade_state"] == ("Shade" if row["shaded"] else "Direct sun"),
                    f"Map tooltip disagrees with color: {label}")


def validate_frontend_datasource(datasource, database):
    require(datasource.get("uid") == DATASOURCE["uid"]
            and datasource.get("type") in ("postgres", DATASOURCE["type"]),
            "Frontend datasource is not the expected built-in PostgreSQL datasource")
    require(datasource.get("user") == "shaderoute_reader",
            "Frontend datasource does not use the reader role")
    json_data = datasource.get("jsonData")
    require(isinstance(json_data, dict)
            and isinstance(json_data.get("database"), str)
            and json_data["database"].strip(),
            "Frontend PostgreSQL datasource has no jsonData.database;"
            " top-level database alone does not configure the frontend default")
    require(json_data["database"] == database,
            "Frontend PostgreSQL database differs from the database tested by the reader")


def validate_frontend_regression():
    legacy = {**DATASOURCE, "user": "shaderoute_reader", "database": "shaderoute"}
    for json_data in (None, {}, {"database": ""}, {"database": "wrong-database"}):
        fixture = {**legacy, "jsonData": json_data}
        try:
            validate_frontend_datasource(fixture, "shaderoute")
        except AssertionError:
            continue
        raise AssertionError("Frontend default database guard accepts a broken legacy configuration")
    validate_frontend_datasource({**legacy, "jsonData": {"database": "shaderoute"}}, "shaderoute")
    print("PASS frontend regression: top-level-only, empty and mismatched databases rejected")


def verify_readback(dashboards, base_url, database):
    require(base_url.startswith(("http://localhost:", "http://127.0.0.1:")),
            "Readback is restricted to WSL-loopback Grafana; use the WSL service port")
    with urlopen(f"{base_url.rstrip('/')}/api/datasources/uid/{DATASOURCE['uid']}",
                 timeout=30) as response:
        datasource = json.load(response)
    validate_frontend_datasource(datasource, database)
    print("PASS frontend PostgreSQL datasource: jsonData.database configured; reader role")
    for dashboard in dashboards:
        with urlopen(f"{base_url.rstrip('/')}/api/dashboards/uid/{dashboard['uid']}",
                     timeout=30) as response:
            result = json.load(response)
        actual = result["dashboard"]
        require(actual.get("uid") == dashboard["uid"], "Local readback UID differs from source")
        require_parity(dashboard, actual, dashboard["uid"])
        require(result["meta"]["provisioned"], f"{dashboard['uid']}: not provisioned")
        require(result["meta"]["folderUid"] == "shaderoute",
                f"{dashboard['uid']}: not in the provisioned ShadeRoute folder")
        print(f"PASS provisioned readback: {dashboard['uid']} (canonical source parity)")
    with urlopen(f"{base_url.rstrip('/')}/api/search?type=dash-db", timeout=30) as response:
        existing_uids = {item["uid"] for item in json.load(response)}
    require(not existing_uids.intersection({"shaderoute-chennai-live", "shaderoute-chennai-replay"}),
            "Obsolete simplified dashboards are still present locally")
    with urlopen(f"{base_url.rstrip('/')}/api/dashboards/home", timeout=30) as response:
        home = json.load(response)
    require(home.get("dashboard", {}).get("uid") == "shaderoute-main"
            or home.get("redirectUri", "").lstrip("/").startswith("d/shaderoute-main/"),
            f"Main is not the home dashboard: {home.get('redirectUri')}")
    print("PASS anonymous Viewer home dashboard: shaderoute-main")

    queries = []
    for dashboard in dashboards:
        scenarios = ("live", "summer_replay") if dashboard["uid"] == "shaderoute-main" else ("",)
        for scenario in scenarios:
            for panel in dashboard["panels"]:
                for target in panel.get("targets", []):
                    queries.append({
                        "refId": f"{dashboard['uid']}-{scenario}-{panel['id']}",
                        "datasource": DATASOURCE,
                        "rawSql": interpolate(target["rawSql"], scenario, "panagal_to_natesan", 12),
                        "format": "table",
                        "intervalMs": 3600000,
                        "maxDataPoints": 10000,
                    })
    require(all("database" not in query and "jsonData" not in query for query in queries),
            "Query API payload must not inject a database missing from the real frontend")
    request = Request(
        f"{base_url.rstrip('/')}/api/ds/query",
        data=json.dumps({"queries": queries, "from": "1779301800000",
                         "to": "1779388200000"}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=120) as response:
        results = json.load(response)["results"]
    for query in queries:
        result = results[query["refId"]]
        require(not result.get("error"), f"Grafana datasource error: {result.get('error')}")
        require(result.get("frames"), f"Grafana returned no frame: {query['refId']}")
        require(any(frame.get("data", {}).get("values")
                    and len(frame["data"]["values"][0]) > 0 for frame in result["frames"]),
                f"Grafana returned empty rows: {query['refId']}")
    print(f"PASS anonymous Grafana PostgreSQL query API: {len(queries)} populated panel results"
          " (no target database injected)")


def public_query_regressions(dashboard, execute):
    panels = {panel["id"]: panel for panel in dashboard["panels"]}
    for shade_sun, decision in (("9.0001", "No detour needed"), ("9", "Shade-preferring")):
        fixture = (
            "SELECT r.route_id, r.trip_id, r.variant, 'summer_replay'::text AS scenario, "
            "DATE '2026-05-21' AS date, 12 AS hour_local, r.walking_minutes, "
            f"CASE WHEN r.variant = 'fastest' THEN 10 ELSE {shade_sun} END AS sun_minutes FROM routes r"
        )
        sql = panels[3]["targets"][0]["rawSql"].replace(
            "WITH noon AS", f"WITH fixture AS ({fixture}), noon AS"
        ).replace("FROM route_hour_summary s", "FROM fixture s")
        rows = execute(sql)
        require(len(rows) == 4 and all(row["Decision"] == decision for row in rows),
                "Noon threshold must use unrounded saving: <1 minute means no detour")
    fixture = (
        "SELECT r.route_id, r.trip_id, r.variant, 'summer_replay'::text AS scenario, "
        "DATE '2026-05-21' AS date, h AS hour_local, r.walking_minutes, "
        "CASE WHEN h IN (6,18) THEN 0 WHEN h = 8 THEN 10 ELSE 20 END AS sun_minutes, "
        "CASE WHEN h IN (6,18) THEN 0 WHEN h = 8 THEN 10 ELSE 20 END AS heat_sun_minutes, "
        "40 AS apparent_temperature FROM routes r CROSS JOIN (VALUES (6),(8),(17),(18)) AS hours(h)"
    )
    sql = panels[2]["targets"][0]["rawSql"].replace(
        "WITH hourly AS", f"WITH fixture AS ({fixture}), hourly AS"
    ).replace("FROM route_hour_summary s", "FROM fixture s")
    rows = execute(sql)
    require(len(rows) == 4 and all(row["Best (IST)"] == "08:00" and row["Avoid (IST)"] == "17:00"
                                  for row in rows),
            "Practical best/worst must exclude lower-exposure 06:00 and 18:00")
    print("PASS three read-only SQL fixtures: sub-minute/one-minute detour and practical best/worst")


def verify_cloud_api(dashboards):
    settings = dict(
        line.split("=", 1) for line in (ROOT / ".env").read_text().splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    )
    base = settings.get("GRAFANA_CLOUD_URL", "").strip().strip("'\"")
    token = settings.get("GRAFANA_CLOUD_TOKEN", "").strip().strip("'\"")
    require(base == "https://gowthamb1711.grafana.net" and token,
            "Cloud validation requires the personal URL and service token in ignored .env")

    def api(path, body=None):
        request = Request(
            base + path, data=None if body is None else json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=120) as response:
                return json.load(response)
        except HTTPError as error:
            raise AssertionError(f"Cloud HTTP {error.code} at {path}; no retry") from None
        except URLError:
            raise AssertionError(f"Cloud transport failure at {path}; no retry") from None

    def query(queries):
        end = int(time.time() * 1000)
        results = api("/api/ds/query", {
            "queries": queries, "from": str(end - 86400000), "to": str(end),
        })["results"]
        rows = {}
        for target in queries:
            ref = target["refId"]
            result = results[ref]
            require(not result.get("error"), f"Cloud query failed: {ref}")
            records = []
            for frame in result.get("frames", []):
                fields = [field["name"] for field in frame["schema"]["fields"]]
                records.extend(dict(zip(fields, row)) for row in zip(*frame["data"]["values"]))
            require(records, f"Empty Cloud query: {ref}")
            rows[ref] = records
        return rows

    def target(sql, ref):
        return {"refId": ref, "datasource": DATASOURCE, "rawSql": sql,
                "format": "table", "intervalMs": 3600000, "maxDataPoints": 10000}

    datasource = api(f"/api/datasources/uid/{DATASOURCE['uid']}")
    validate_frontend_datasource(datasource, "shaderoute")
    require(api(f"/api/datasources/uid/{DATASOURCE['uid']}/health").get("status") == "OK",
            "Cloud datasource health is not OK")
    for dashboard in dashboards:
        saved = api(f"/api/dashboards/uid/{dashboard['uid']}")
        require(saved["meta"]["folderUid"] == "shaderoute", "Cloud dashboard outside ShadeRoute")
        require_parity(dashboard, saved["dashboard"], "Cloud " + dashboard["uid"])
    trips = query([target(dashboards[0]["templating"]["list"][1]["query"], "trips")])["trips"]
    require(len(trips) == 4 and len({row["__value"] for row in trips}) == 4,
            "Cloud trip variable must expose four unique trips")
    count = 0
    for dashboard in dashboards:
        combinations = itertools.product(("live", "summer_replay"), trips, range(6, 19)) \
            if dashboard["uid"] == "shaderoute-main" else [("", {"__value": ""}, 12)]
        for scenario, trip, hour in combinations:
            queries, checks = [], []
            context = f"{dashboard['uid']}/{scenario}/{trip['__value']}/{hour}"
            for panel in dashboard["panels"]:
                for index, item in enumerate(panel.get("targets", [])):
                    ref = f"p{panel['id']}-{index}"
                    queries.append(target(interpolate(item["rawSql"], scenario, trip["__value"], hour), ref))
                    checks.append((ref, panel))
            rows = query(queries)
            for ref, panel in checks:
                validate_rows(panel, rows[ref], context)
            count += len(queries)
        print(f"PASS Cloud {dashboard['uid']}: all {len(dashboard['panels'])} panels;"
              " source parity and every query populated"
              + (" for all 104 selections" if dashboard["uid"] == "shaderoute-main" else ""))
    print(f"PASS personal Cloud API: four trip options, 104 selections, {count} panel queries")
    public = next(d for d in dashboards if d["uid"] == "shaderoute-public")
    public_query_regressions(public, lambda sql: query([target(sql, "regression")])["regression"])
    hot = query([target("SELECT count(*) FILTER (WHERE abs(heat_sun_minutes - sun_minutes) > 0.00001) AS differences FROM route_hour_summary WHERE scenario = 'summer_replay' AND date = DATE '2026-05-21'", "hot")])["hot"]
    require(hot[0]["differences"] == 0, "Public charts omit hot-sun series but stored values differ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grafana-url", help="Also compare WSL-local readback, e.g. http://localhost:3300")
    parser.add_argument("--cloud-readback-dir", type=Path,
                        help="Compare only the three saved Cloud resource JSON files; no Cloud requests")
    parser.add_argument("--cloud", action="store_true",
                        help="Also validate every selection through the personal Cloud API using ignored .env")
    parser.add_argument("--cloud-only", action="store_true",
                        help="Validate Cloud without contacting or starting any local application container")
    args = parser.parse_args()
    if args.cloud_only and (args.grafana_url or args.cloud_readback_dir):
        parser.error("--cloud-only cannot be combined with local or file-based readback")
    dashboards = [
        json.loads((ROOT / "grafana" / "dashboards" / f"{uid}.json").read_text())
        for uid in ("shaderoute-main", "shaderoute-health", "shaderoute-public", "shaderoute-same-walk")
    ]
    for dashboard in dashboards:
        validate_shape(dashboard)
    print("PASS dashboard JSON, variables, colors, plugins and replay contracts")
    validate_canonicalization(dashboards[0])
    validate_frontend_regression()
    validate_stat_regression(dashboards[0])
    validate_mobile_regression(dashboards[2])
    if args.cloud_only:
        verify_cloud_api(dashboards)
        return
    if args.cloud_readback_dir:
        verify_cloud_files(dashboards, args.cloud_readback_dir)
    identity, trips, geometry = sql_rows([
        "SELECT current_user AS role, current_setting('transaction_read_only') AS read_only,"
        " (now() AT TIME ZONE 'Asia/Kolkata')::date AS today, current_database() AS database",
        "SELECT r.trip_id FROM routes r GROUP BY r.trip_id ORDER BY r.trip_id",
        "SELECT PostGIS_Version() AS postgis_version,"
        " bool_and(ST_SRID(rp.geom) = 4326 AND ST_X(rp.geom) = rp.lon"
        " AND ST_Y(rp.geom) = rp.lat) AS point_coordinates_match"
        " FROM route_points rp",
    ])
    require(identity[0]["role"] == "shaderoute_reader" and identity[0]["read_only"] == "on",
            "Tests did not use the reader in a read-only transaction")
    today = identity[0]["today"]
    require(geometry[0]["point_coordinates_match"] is True,
            "Map coordinates disagree with the PostGIS WGS84 point geometries")
    print(f"PASS actual PostGIS {geometry[0]['postgis_version']} / WGS84 point geometry")
    require(len(trips) == 4, f"Expected four trips, found {len(trips)}")
    main_dashboard = dashboards[0]
    trip_query = main_dashboard["templating"]["list"][1]["query"]
    trip_options = sql_rows([trip_query])[0]
    require({r["__value"] for r in trip_options} == {r["trip_id"] for r in trips},
            "Trip variable does not expose all configured trips")

    queries, checks = [], []
    for scenario, trip_row, hour in itertools.product(("live", "summer_replay"), trips, range(6, 19)):
        trip = trip_row["trip_id"]
        context = f"{scenario}/{trip}/{hour:02d}"
        for panel in main_dashboard["panels"]:
            for target in panel.get("targets", []):
                queries.append(interpolate(target["rawSql"], scenario, trip, hour))
                checks.append((panel, context))
    for dashboard in dashboards[1:]:
        for panel in dashboard["panels"]:
            for target in panel.get("targets", []):
                queries.append(target["rawSql"])
                checks.append((panel, dashboard["uid"]))
    for (panel, context), rows in zip(checks, sql_rows(queries)):
        validate_rows(panel, rows, context)
        if context.startswith(("live/", "summer_replay/")) and panel["id"] == 12:
            require({row["Variant"] for row in rows} == {"fastest", "shade"},
                    f"{context}: comparison missing a route variant")
        if context.startswith(("live/", "summer_replay/")) and panel["id"] == 9:
            scenario = context.split("/")[0]
            selected = rows[0]["Selected date"]
            if scenario == "summer_replay":
                require(selected == "2026-05-21", f"{context}: wrong replay date")
            else:
                require(selected == today, f"{context}: live date is not Chennai today")
        if context == "shaderoute-public":
            if panel["id"] in (2, 3):
                require(len(rows) == 4, f"Public panel {panel['id']} does not cover all four trips")
            if panel["id"] == 21:
                require(len(rows) == 8, "Public comparison does not cover eight route variants")
            if panel["type"] == "geomap":
                require({r["trip"] for r in rows} == {r["trip_id"] for r in trips},
                        "Public map does not cover all four trips")
    print(f"PASS reader SQL: 104 combinations (2 scenarios × 4 trips × 13 hours); "
          f"{len(queries)} panel queries; every required panel nonempty")
    print("PASS 13-hour categorical sun + hot-sun heroes (not clipped by dashboard time range)"
          " and both numeric blue/orange map variants")

    failure_panel = next(p for p in dashboards[1]["panels"] if p["id"] == 8)
    healthy_sql = failure_panel["targets"][0]["rawSql"].replace(
        "p.status = 'failure'", "p.status = 'failure' AND FALSE"
    )
    sentinel = sql_rows([healthy_sql])[0]
    require(len(sentinel) == 1 and sentinel[0]["Job"] == "No failures in the last 24 hours",
            "Healthy failure table has no nonempty sentinel")
    print("PASS healthy failure sentinel (empty failure set exercised without modifying data)")
    if args.grafana_url:
        verify_readback(dashboards, args.grafana_url, identity[0]["database"])
    if args.cloud:
        verify_cloud_api(dashboards)


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
