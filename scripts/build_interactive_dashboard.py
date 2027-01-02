#!/usr/bin/env python3
"""Reproducibly embed the reviewed SQL/Business Charts code in the source-of-truth JSON."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "grafana/dashboards/shaderoute-interactive.json"
DS = {"type": "grafana-postgresql-datasource", "uid": "fg90un5lo1iiof"}
DEPARTURE = "to_timestamp(${__to}/1000.0)"
ARGS = "${start:sqlstring},${end:sqlstring}," + DEPARTURE
SUMMARY = f"SELECT * FROM sr_summary({ARGS})"
PAYLOAD = f"SELECT sr_payload({ARGS}) AS payload"
MAP = f"SELECT sr_map_payload({ARGS}) AS payload"
SHADOW = f"SELECT sr_shadow_payload({ARGS}) AS payload"
CYAN, AMBER, IVORY, NAVY = "#49d9df", "#ffbf61", "#f4eee2", "#071525"
panels = []


def target(query):
    return {"refId": "A", "datasource": DS, "editorMode": "code", "format": "table",
            "rawQuery": True, "rawSql": query}


def panel(kind, title, x, y, w, h, options, query=None, fields=None):
    value = {"id": len(panels) + 1, "type": kind, "title": title, "transparent": True,
             "gridPos": {"x": x, "y": y, "w": w, "h": h}, "options": options,
             "fieldConfig": fields or {"defaults": {}, "overrides": []}}
    if query:
        value["datasource"], value["targets"] = DS, [target(query)]
    panels.append(value)
    return value


def text(title, chapter, heading, subheading, y):
    html = f"""<div style="background:{NAVY};color:{IVORY};padding:18px 24px;font-family:Arial,sans-serif">
<div style="color:{CYAN};font-size:13px;letter-spacing:2px">{chapter}</div>
<h1 style="font-size:clamp(25px,3vw,42px);line-height:1.1;margin:10px 0">{heading}</h1>
<p style="font-size:14px;line-height:1.5;margin:0">{subheading}</p></div>"""
    panel("text", title, 0, y, 24, 5, {"mode": "html", "content": html})


def chart(title, filename, x, y, w, h, query=PAYLOAD, replacements=None):
    code = (ROOT / "grafana/interactive" / filename).read_text()
    for before, after in (replacements or {}).items():
        code = code.replace(before, after)
    panel("volkovlabs-echarts-panel", title, x, y, w, h,
          {"editorMode": "code", "renderer": "canvas", "map": "none",
           "themeEditor": {"name": "default", "config": "{}"}, "getOption": code}, query)


def canvas_text(name, field, top, size, fixed=None):
    return {"name": name, "type": "text" if fixed is not None else "metric-value",
            "placement": {"left": 24, "right": 24, "top": top, "height": {"brand": 28, "verdict": 104, "tradeoff": 70, "freshness": 60}[name]},
            "constraint": {"horizontal": "leftright", "vertical": "top"},
            "config": {"align": "left", "valign": "middle", "size": size,
                       "color": {"fixed": IVORY},
                       "text": {"mode": "fixed" if fixed is not None else "field",
                                "fixed": fixed or "", "field": field or ""}}}


verdict = f"""
WITH s AS ({SUMMARY}), values AS(
 SELECT max(sun_minutes) FILTER(WHERE variant='fastest')-
        max(sun_minutes) FILTER(WHERE variant='shade') AS saving,
        max(feels_like) AS feels,min(weather_updated) AS updated,
        max(walking_minutes) FILTER(WHERE variant='shade')-
        max(walking_minutes) FILTER(WHERE variant='fastest') AS extra FROM s),
 hours AS(
 SELECT h, p.sun_minutes FROM generate_series(8,17) h
 CROSS JOIN LATERAL sr_summary(${{start:sqlstring}},${{end:sqlstring}},
  (({DEPARTURE} AT TIME ZONE 'Asia/Kolkata')::date + h*interval '1 hour') AT TIME ZONE 'Asia/Kolkata') p
 WHERE p.variant='shade' AND h>=extract(hour FROM {DEPARTURE} AT TIME ZONE 'Asia/Kolkata')),
 best AS(SELECT h FROM hours ORDER BY sun_minutes,h LIMIT 1)
SELECT CASE WHEN updated IS NULL OR updated<now()-interval '2 hours' THEN 'Weather update delayed'
 WHEN feels IS NULL THEN 'Weather unavailable'
 WHEN feels>=40 AND saving>=2 THEN 'Take the coolest route'
 WHEN saving<1 OR feels<40 THEN 'Fastest route is fine'
 WHEN EXISTS(SELECT 1 FROM best) THEN 'Wait until '||(SELECT lpad(h::text,2,'0') FROM best)||':00'
 ELSE 'Daylight hours finished' END AS verdict,
 CASE WHEN updated IS NULL OR updated<now()-interval '2 hours' OR feels IS NULL THEN 2
 WHEN feels>=40 AND saving>=2 THEN 0 WHEN saving<1 OR feels<40 THEN 0 ELSE 1 END AS decision,
 round(saving::numeric,1)::text||' min less modelled sun · '||round(extra::numeric,1)::text||' min extra walking' AS tradeoff,
 'Last updated '||coalesce(to_char(updated AT TIME ZONE 'Asia/Kolkata','DD Mon HH24:MI'),'unavailable')||
 ' IST · hour-specific geometry + hourly weather · not safety advice' AS freshness FROM values
"""
panel("canvas", "Your answer", 0, 0, 24, 10,
      {"inlineEditing": False, "panZoom": False, "zoomToContent": False, "showAdvancedTypes": False,
       "root": {"name": "ShadeRoute verdict", "type": "frame",
                "background": {"color": {"fixed": "#157354", "field": "decision"}},
                "elements": [
                    canvas_text("brand", None, 12, 12, "SHADEROUTE / SAME WALK. DIFFERENT SUN."),
                    canvas_text("verdict", "verdict", 40, 32),
                    canvas_text("tradeoff", "tradeoff", 146, 18),
                    canvas_text("freshness", "freshness", 215, 12)]}},
      verdict, {"defaults": {"thresholds": {"mode": "absolute", "steps": [
          {"color": "#157354", "value": None}, {"color": AMBER, "value": 1},
          {"color": "#cf4b49", "value": 2}]}}, "overrides": []})
chart("Both routes · pan and zoom", "map.js", 0, 10, 24, 19, MAP, {"__EXPOSED__": "false"})

for i, (variant, label, color) in enumerate((("fastest", "Fastest", AMBER), ("shade", "More shade", CYAN))):
    query = f"""SELECT round(walking_minutes::numeric,1) AS "Walking min",
 round(sun_minutes::numeric,1) AS "Sun min"
 FROM sr_summary({ARGS}) WHERE variant='{variant}'"""
    panel("stat", f"{label} · network estimates", i * 12, 29, 12, 5,
          {"colorMode": "value", "graphMode": "none", "justifyMode": "center",
           "textMode": "value_and_name", "orientation": "horizontal",
           "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}},
          query, {"defaults": {"color": {"mode": "fixed", "fixedColor": color}, "decimals": 1},
                  "overrides": []})

text("Walk Replay", "02 / WALK REPLAY", "Replay the walk.",
     "Press play or scrub along either route. The walker and cumulative sun counter use weighted 5 m samples, not a simulated sensor feed.", 31)
chart("Fastest · animated walk", "replay.js", 0, 36, 12, 14, replacements={"__VARIANT__": "fastest"})
chart("More shade · animated walk", "replay.js", 12, 36, 12, 14, replacements={"__VARIANT__": "shade"})
text("Shadow clock", "03 / SHADOW CLOCK", "A street's shadow clock.",
     "One actual edge on your fastest route, selected by exposed length. Same tile and scale at all three hours; white line is the street.", 50)
for i, hour in enumerate((8, 12, 16)):
    query = f"""WITH p AS({SHADOW})
 SELECT jsonb_set(payload,'{{frames}}',
   (SELECT jsonb_agg(f) FROM jsonb_array_elements(payload->'frames') f WHERE (f->>'hour')::int={hour})) AS payload FROM p"""
    chart(f"{hour:02}:00 · true shadow mask", "shadow.js", i * 8, 55, 8, 12,
          query, {"__HOUR__": str(hour)})

trend = f"""SELECT h AS hour,variant,sun_minutes
 FROM generate_series(6,18) h CROSS JOIN LATERAL sr_summary(${{start:sqlstring}},${{end:sqlstring}},
 (({DEPARTURE} AT TIME ZONE 'Asia/Kolkata')::date+h*interval '1 hour') AT TIME ZONE 'Asia/Kolkata') p
 ORDER BY h,variant"""
chart("Estimated sun by departure · selected day", "departure.js", 0, 67, 24, 10, trend)

best = f"""WITH hours AS(
 SELECT h,p.sun_minutes FROM generate_series(8,17) h
 CROSS JOIN LATERAL sr_summary(${{start:sqlstring}},${{end:sqlstring}},
 (({DEPARTURE} AT TIME ZONE 'Asia/Kolkata')::date+h*interval '1 hour') AT TIME ZONE 'Asia/Kolkata') p
 WHERE p.variant='shade')
 SELECT coalesce((SELECT lpad(h::text,2,'0')||':00 IST · '||round(sun_minutes::numeric,1)||' min sun'
 FROM hours WHERE h>=extract(hour FROM {DEPARTURE} AT TIME ZONE 'Asia/Kolkata')
 ORDER BY sun_minutes,h LIMIT 1),'Daylight hours finished') AS "Best remaining departure",
 (SELECT lpad(h::text,2,'0')||':00 IST · '||round(sun_minutes::numeric,1)||' min sun'
 FROM hours ORDER BY sun_minutes,h LIMIT 1) AS "Best departure · 08–17",
 (SELECT lpad(h::text,2,'0')||':00 IST · '||round(sun_minutes::numeric,1)||' min sun'
 FROM hours ORDER BY sun_minutes DESC,h LIMIT 1) AS "Worst departure · 08–17"
"""
chart("Best / worst · more shade", "best.js", 0, 77, 24, 7, best)
text("Street view", "04 / THE STREET", "Where the shade runs out.",
     "Orbit the buildings from our own model. Cyan/amber ground samples are calculated shadows, not street photographs or a satellite temperature measurement.", 82)
chart("3D · real OSM footprints / model heights", "model3d.js", 0, 87, 24, 17, SHADOW)
chart("01 · Exposed stretch / you're here", "map.js", 0, 104, 16, 12, MAP, {"__EXPOSED__": "true"})
panel("text", "Your street photo", 16, 104, 8, 12,
      {"mode": "html", "content": f'<div style="background:{NAVY};color:{IVORY};padding:24px;font-size:24px;overflow-wrap:anywhere">Street photo · pending<br><small style="font-size:14px">Add your own photo in docs/photos/<br>interactive-exposed-street.jpg<br>No generated image is presented as field evidence.</small></div>'})
text("Current weather", "LIVE / HOURLY WEATHER", "The weather behind the answer.",
     "Hourly Open-Meteo forecast, shared by both routes. Range end chooses route time; range filters this chart. Reload manually.", 116)
weather = f"""SELECT ts AS time,temperature AS "Temperature",apparent_temperature AS "Feels like",
 cloud_cover AS "Cloud cover",uv_index AS "UV"
 FROM weather_hourly WHERE scenario='live' AND $__timeFilter(ts) ORDER BY ts LIMIT 72"""
panel("timeseries", "Weather · your selected range", 0, 121, 24, 10,
      {"legend": {"displayMode": "list", "placement": "bottom", "showLegend": True},
       "tooltip": {"mode": "multi", "sort": "none"}}, weather,
      {"defaults": {"unit": "celsius", "custom": {"lineWidth": 2}}, "overrides": [
          {"matcher": {"id": "byName", "options": "Cloud cover"}, "properties": [{"id": "unit", "value": "percent"}, {"id": "custom.axisPlacement", "value": "right"}]},
          {"matcher": {"id": "byName", "options": "UV"}, "properties": [{"id": "unit", "value": "none"}, {"id": "custom.axisPlacement", "value": "right"}]}]})
panels[-1]["targets"][0]["format"] = "time_series"
for i, (field, title, maximum, unit) in enumerate((("feels_like", "Feels like · selected hour", 50, "celsius"),
                                                 ("uv", "UV · selected hour", 12, "none"))):
    query = f"SELECT max({field}) AS value FROM sr_summary({ARGS})"
    panel("gauge", title, i * 12, 131, 12, 7,
          {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
           "showThresholdLabels": False, "showThresholdMarkers": True},
          query, {"defaults": {"min": 0, "max": maximum, "unit": unit, "decimals": 1,
                              "thresholds": {"mode": "absolute", "steps": [
                                  {"color": "#157354", "value": None},
                                  {"color": AMBER, "value": 32 if field == "feels_like" else 3},
                                  {"color": "#cf4b49", "value": 40 if field == "feels_like" else 6}]}},
                  "overrides": []})
text("How we know", "05 / HOW WE KNOW", "How we know.",
     'Estimates, with their uncertainty visible. <a href="https://github.com/gowthamsandaka/shaderoute">Read the code and source notes on GitHub</a>.', 138)
panel("stat", "Most building heights are estimated.", 0, 143, 24, 4,
      {"colorMode": "value", "graphMode": "none", "textMode": "value_and_name",
       "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}},
      "SELECT value AS \"Default-height buildings\" FROM coverage WHERE metric='building_height_default_pct'",
      {"defaults": {"unit": "percent", "decimals": 1, "color": {"mode": "fixed", "fixedColor": AMBER}}, "overrides": []})
for i, (name, detail, url, licence) in enumerate((
    ("OpenStreetMap", "Walking network and building footprints", "https://www.openstreetmap.org/copyright", "ODbL 1.0 · © contributors"),
    ("Meta / WRI", "Canopy height · imagery Feb–Apr 2020", "https://data.source.coop/tge-labs/meta-chm-v2/", "CC BY 4.0"),
    ("Open-Meteo", "Hourly weather forecast / retained hourly data", "https://open-meteo.com/", "CC BY 4.0"))):
    panel("text", name, i * 8, 147, 8, 7, {"mode": "html", "content":
          f'<div style="background:{NAVY};color:{IVORY};padding:18px"><h2 style="color:{CYAN};margin:0 0 12px">{name}</h2><p style="margin:0 0 10px;line-height:1.4">{detail}</p><a href="{url}">{licence}</a></div>'})
panel("text", "Model illustration · not evidence", 0, 152, 24, 12,
      {"mode": "html", "content": '<div style="text-align:center;color:#f4eee2">Model illustration · not field evidence<br><img style="max-width:100%;max-height:330px" alt="Supplied ShadeRoute model concept illustration, not actual route data" src="https://raw.githubusercontent.com/gowthamsandaka/shaderoute/main/docs/images/shaderoute-method-concept.png"></div>'})
panel("text", "Assumptions / limits", 0, 164, 24, 9,
      {"mode": "html", "content": f"""<div style="background:{NAVY};color:{IVORY};padding:24px;line-height:1.5;font-size:14px">
<h2 style="color:{CYAN}">An estimate, with limits.</h2>
<p>Real OSM buildings + canopy heights → 2 m shadow grid → weighted 5 m walk samples.</p>
<p>Walking speed: 4.8 km/h. The departure-hour shade is held for the whole network walk. “Coolest” means least modelled sun, not measured temperature. Clouds do not erase geometric exposure.</p>
<p>Landmark access (up to 150 m) is not modelled. Night / sun below 3° does not mean safe conditions.</p>
<p>Hourly weather refresh can be delayed. Model history: two previous days + today. Refresh manually. The 3D ground is real model output; graphics lighting is illustrative.</p>
<p><a href="https://github.com/gowthamsandaka/shaderoute/blob/main/docs/INTERACTIVE.md">Calculation details, verdict rules and limitations</a></p>
<p style="color:{AMBER};font-size:18px">Modeled sun exposure · not safety advice</p></div>"""})
panel("table", "Other walks · detour check", 0, 176, 24, 10,
      {"showHeader": True, "cellHeight": "lg"},
      f"""SELECT r.from_label||' → '||r.to_label AS "Walk",
 s.hour_local::text||':00 IST' AS "Hour",
 CASE WHEN max(s.sun_minutes) FILTER(WHERE r.variant='fastest')-
 max(s.sun_minutes) FILTER(WHERE r.variant='shade')<1 THEN 'No detour needed'
 ELSE round((max(s.sun_minutes) FILTER(WHERE r.variant='fastest')-
 max(s.sun_minutes) FILTER(WHERE r.variant='shade'))::numeric,1)||' min less sun' END AS "Result"
 FROM routes r JOIN route_hour_summary s USING(route_id)
 WHERE s.scenario='live' AND s.date=({DEPARTURE} AT TIME ZONE 'Asia/Kolkata')::date
 AND s.hour_local=least(18,greatest(6,extract(hour FROM {DEPARTURE} AT TIME ZONE 'Asia/Kolkata')::integer))
 GROUP BY r.trip_id,r.from_label,r.to_label,s.hour_local ORDER BY r.trip_id""",
      {"defaults": {"custom": {"cellOptions": {"type": "auto", "wrapText": True}}}, "overrides": [
          {"matcher": {"id": "byName", "options": name},
           "properties": [{"id": "custom.width", "value": width}]}
          for name, width in (("Walk", 170), ("Hour", 70), ("Result", 90))]})

places = "SELECT name||' · '||category AS __text,id AS __value FROM routing_places ORDER BY name,id"
for value in panels:
    if value["gridPos"]["y"] >= 31 and value["type"] != "table":
        value["gridPos"]["y"] += 3
for value in panels:
    if value["gridPos"]["y"] >= 85:
        value["gridPos"]["y"] += 2
    if value["gridPos"]["y"] >= 157:
        value["gridPos"]["y"] += 2
heading_titles = {"Walk Replay", "Shadow clock", "Street view", "Current weather", "How we know"}
heading_rows = [p["gridPos"]["y"] for p in panels if p["title"] in heading_titles]
footer_row = next(p["gridPos"]["y"] for p in panels if p["title"] == "Assumptions / limits")
for value in panels:
    original_y = value["gridPos"]["y"]
    value["gridPos"]["y"] += 3 * sum(original_y > y for y in heading_rows)
    if value["title"] in heading_titles:
        value["gridPos"]["h"] = 8
    if value["title"] == "Assumptions / limits":
        value["gridPos"]["h"] = 20
    if original_y > footer_row:
        value["gridPos"]["y"] += 11
dashboard = {
    "uid": "shaderoute-interactive", "title": "ShadeRoute — Choose your walk.",
    "description": "Interactive landmark routing with pgRouting, hourly weather and date-specific geometric shade. Public story is preserved separately.",
    "tags": ["ShadeRoute", "interactive", "modelled-shade"], "schemaVersion": 39,
    "version": 0, "editable": True, "style": "dark", "timezone": "Asia/Kolkata",
    "refresh": "", "time": {"from": "now-2h", "to": "now"},
    "timepicker": {"refresh_intervals": [], "time_options": ["2h", "24h", "2d"],
                  "quick_ranges": [{"from": "now-" + span, "to": "now", "display": label}
                                  for span, label in (("2h", "Last 2 hours"),
                                                      ("24h", "Last 24 hours"),
                                                      ("2d", "Last 2 days"))]},
    "templating": {"list": [
        {"name": name, "label": label, "type": "query", "datasource": DS,
         "definition": places if name == "start" else places.replace("ORDER BY", "WHERE id<>${start:sqlstring} ORDER BY"),
         "query": places if name == "start" else places.replace("ORDER BY", "WHERE id<>${start:sqlstring} ORDER BY"),
         "includeAll": False, "sort": 1, "options": [], "current": {}}
        for name, label in (("start", "Start place"), ("end", "End place"))]},
    "annotations": {"list": [{"name": "Noon", "enable": True, "hide": True, "datasource": DS,
        "iconColor": AMBER, "target": {"refId": "Anno", "format": "table", "rawQuery": True,
        "rawSql": f"SELECT ((({DEPARTURE} AT TIME ZONE 'Asia/Kolkata')::date+interval '12 hours') AT TIME ZONE 'Asia/Kolkata') AS time, '12:00 IST · noon' AS text"}}]},
    "links": [{"title": "Preserved public story", "type": "link",
               "url": "https://gowthamb1711.grafana.net/public-dashboards/b4bd3b0a4ff841cea7dc2ce2a9e0bf8a", "targetBlank": True}],
    "panels": panels,
}
if DEST.is_file():
    previous = json.loads(DEST.read_text())
    currents = {v["name"]: v.get("current", {}) for v in previous.get("templating", {}).get("list", [])}
    for variable in dashboard["templating"]["list"]:
        variable["current"] = currents.get(variable["name"], {})
DEST.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n")
print(f"Built {DEST.name}: {len(panels)} panels; no auto-refresh")
