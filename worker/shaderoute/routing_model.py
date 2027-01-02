from __future__ import annotations

import json
import logging
from datetime import date, timedelta

import networkx as nx
import numpy as np
import osmnx as ox
import rasterio
from pyproj import Transformer
from rasterio.transform import rowcol
from shapely.geometry import shape

from shaderoute.config import DATA_ROOT, load_settings
from shaderoute.db import connect
from shaderoute.route_analysis import _edge_line
from shaderoute.routes import METRIC_CRS, route_length_m, sample_line
from shaderoute.shadows import compute_shadow_mask
from shaderoute.sun import solar_position


def sampled_exposure(distances: np.ndarray, shaded: np.ndarray) -> float:
    if len(distances) != len(shaded) or len(distances) < 2:
        raise ValueError("Exposure needs matching sample distances and shade states")
    spans = np.diff(distances)
    if np.any(spans < 0):
        raise ValueError("Sample distances must increase")
    return float(np.sum(spans * (1 - shaded[:-1].astype(np.uint8))))


def ingest_graph() -> dict[str, int]:
    graph = ox.load_graphml(DATA_ROOT / "walk.graphml")
    project = Transformer.from_crs("EPSG:4326", METRIC_CRS, always_xy=True)
    raster_project = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    edges = []
    retained = nx.DiGraph()
    with rasterio.open(DATA_ROOT / "surface_height.tif") as raster:
        bounds = raster.bounds
        for u, v, key, data in sorted(graph.edges(keys=True, data=True)):
            line = _edge_line(graph, u, v, data)
            length = route_length_m(line)
            if length <= 0:
                continue
            points = sample_line(line, 5)
            xy = [raster_project.transform(p.x, p.y) for p in points]
            if not all(bounds.left <= x < bounds.right and bounds.bottom < y <= bounds.top for x, y in xy):
                continue
            samples = [[round(p.x, 7), round(p.y, 7), min(i * 5.0, length)] for i, p in enumerate(points)]
            edges.append((len(edges) + 1, int(u), int(v), length, line.wkt, json.dumps(samples)))
            retained.add_edge(u, v)
        component = max(nx.strongly_connected_components(retained), key=len)
        edges = [e for e in edges if e[1] in component and e[2] in component]
        node_ids = sorted(component)
        nodes = [(int(n), float(graph.nodes[n]["x"]), float(graph.nodes[n]["y"])) for n in node_ids]
        metric_nodes = np.array([project.transform(lon, lat) for _, lon, lat in nodes])
        west, south = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True).transform(bounds.left, bounds.bottom)
        east, north = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True).transform(bounds.right, bounds.top)

    # One bounded OSM request supplies actual named public landmarks, not arbitrary synthetic places.
    features = ox.features_from_bbox(
        (west, south, east, north),
        tags={"railway": ["station", "halt"], "station": "subway", "leisure": "park",
              "amenity": ["bus_station", "place_of_worship", "college", "university", "marketplace"],
              "highway": "bus_stop"},
    )
    places = []
    used_nodes: set[int] = set()
    for osm_id, feature in features.sort_index().iterrows():
        name = feature.get("name:en")
        if not isinstance(name, str) or not name.strip():
            name = feature.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        point = feature.geometry.representative_point()
        if not (west <= point.x <= east and south <= point.y <= north):
            continue
        x, y = project.transform(point.x, point.y)
        distances = np.hypot(metric_nodes[:, 0] - x, metric_nodes[:, 1] - y)
        nearest = int(np.argmin(distances))
        node_id = nodes[nearest][0]
        if distances[nearest] > 150 or node_id in used_nodes:
            continue
        category = next((str(feature[k]) for k in ("amenity", "leisure", "railway", "highway")
                         if isinstance(feature.get(k), str)), "landmark")
        places.append((f"{osm_id[0]}-{osm_id[1]}", name.strip(), category, node_id,
                       float(distances[nearest]), point.x, point.y))
        used_nodes.add(node_id)
    if len(places) < 12:
        raise RuntimeError(f"Only {len(places)} connected named OSM landmarks; need at least 12 for the route checks")

    building_data = json.loads((DATA_ROOT / "modeled_buildings.geojson").read_text())
    buildings = [(i + 1, float(f["properties"]["model_height_m"]), shape(f["geometry"]).wkt)
                 for i, f in enumerate(building_data["features"])]
    with connect() as connection:
        if connection.execute("SELECT count(*) FROM routing_edges").fetchone()[0]:
            raise RuntimeError("Routing graph already exists; do not replace it or discard model history blindly")
        with connection.cursor() as cursor:
            cursor.executemany("INSERT INTO routing_nodes VALUES(%s,ST_SetSRID(ST_MakePoint(%s,%s),4326))", nodes)
            cursor.executemany(
                "INSERT INTO routing_edges VALUES(%s,%s,%s,%s,ST_GeomFromText(%s,4326),%s::jsonb)", edges)
            cursor.executemany(
                "INSERT INTO routing_places VALUES(%s,%s,%s,%s,%s,ST_SetSRID(ST_MakePoint(%s,%s),4326))", places)
            cursor.executemany(
                "INSERT INTO routing_buildings VALUES(%s,%s,ST_GeomFromText(%s,4326))", buildings)
        connection.execute("INSERT INTO routing_coverage VALUES(1,ST_MakeEnvelope(%s,%s,%s,%s,4326))",
                           (west, south, east, north))
    return {"nodes": len(nodes), "edges": len(edges), "places": len(places), "buildings": len(buildings)}


def refresh_edge_hours(
    today: date, include_canopy: bool = True, only_hour: tuple[date, int] | None = None,
    calendar_day: date | None = None,
) -> int:
    if only_hour is not None and calendar_day is not None:
        raise ValueError("Choose one model hour or one calendar date, not both")
    if only_hour is not None and not 0 <= only_hour[1] <= 23:
        raise ValueError("Model hour must be between 0 and 23")
    edge_cache = "routing_edge_hours" if include_canopy else "routing_edge_hours_nocanopy"
    tile_cache = "routing_shadow_tiles" if include_canopy else "routing_shadow_tiles_nocanopy"
    settings = load_settings()
    with connect() as connection:
        if connection.execute("SELECT to_regclass('public.routing_edges')").fetchone()[0] is None:
            logging.getLogger("shaderoute").info("Interactive routing is not initialized; preserving original refresh")
            return 0
        records = connection.execute("SELECT id,samples FROM routing_edges ORDER BY id").fetchall()
        completed = set(connection.execute(
            f"""SELECT date,hour_local FROM {edge_cache}
               GROUP BY date,hour_local HAVING count(*)=%s""", (len(records),)).fetchall())
        tiles_completed = set(connection.execute(
            f"SELECT DISTINCT date,hour_local FROM {tile_cache}").fetchall())
    if not records:
        raise RuntimeError("The routing graph is empty")
    points = np.array([[p[0], p[1]] for _, samples in records for p in samples])
    lengths = [len(samples) for _, samples in records]
    offsets = np.cumsum([0, *lengths])
    projector = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    center_lon, center_lat = points.mean(axis=0)
    count = 0
    surface_path = DATA_ROOT / ("surface_height.tif" if include_canopy else "surface_height_nocanopy.tif")
    if not include_canopy and not surface_path.is_file():
        from shaderoute.height_grid import build_height_grid
        build_height_grid(include_canopy=False)
    with rasterio.open(surface_path) as raster:
        height = raster.read(1)
        x, y = projector.transform(points[:, 0], points[:, 1])
        rows, cols = rowcol(raster.transform, x, y)
        rows, cols = np.asarray(rows), np.asarray(cols)
        if np.any(rows < 0) or np.any(cols < 0) or np.any(rows >= height.shape[0]) or np.any(cols >= height.shape[1]):
            raise RuntimeError("Routing samples lie outside the measured model grid")
        days = (calendar_day,) if calendar_day is not None else (only_hour[0],) if only_hour else (
            today - timedelta(days=2), today - timedelta(days=1), today, today + timedelta(days=1))
        for day in days:
            hours = range(6, 19) if calendar_day is not None else (only_hour[1],) if only_hour else range(24)
            for hour in hours:
                if (day, hour) in completed and (hour not in (8, 12, 16) or (day, hour) in tiles_completed):
                    continue
                azimuth, elevation = solar_position(day, hour, float(center_lat), float(center_lon), str(settings["timezone"]))
                mask = compute_shadow_mask(
                    height, azimuth, elevation, float(settings["grid_resolution_m"]),
                    float(settings["sunrise_elevation_threshold_deg"]), float(settings["shadow_ray_max_distance_m"]))
                states = mask[rows, cols]
                incoming = []
                if (day, hour) not in completed:
                    for index, (edge_id, samples) in enumerate(records):
                        shade = states[offsets[index]:offsets[index + 1]]
                        sun_m = sampled_exposure(np.array([p[2] for p in samples]), shade)
                        incoming.append((edge_id, day, hour, sun_m, "".join(map(str, shade.tolist()))))
                with connect() as connection:
                    with connection.cursor() as cursor:
                        cursor.execute("""CREATE TEMP TABLE sr_edge_stage(
                            edge_id bigint,date date,hour_local int,sun_m double precision,shade_bits text
                            ) ON COMMIT DROP""")
                        with cursor.copy("COPY sr_edge_stage FROM STDIN") as incoming_rows:
                            for record in incoming:
                                incoming_rows.write_row(record)
                        cursor.execute(
                            f"""INSERT INTO {edge_cache}(edge_id,date,hour_local,sun_m,shade_bits)
                               SELECT * FROM sr_edge_stage WHERE true
                               ON CONFLICT(edge_id,date,hour_local) DO UPDATE SET
                               sun_m=excluded.sun_m,shade_bits=excluded.shade_bits,updated_at=now()""")
                        if hour in (8, 12, 16) and (day, hour) not in tiles_completed:
                            tiles = []
                            to_wgs84 = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
                            for row in range(0, height.shape[0], 128):
                                for col in range(0, height.shape[1], 128):
                                    tile = mask[row:row + 128, col:col + 128]
                                    left, top = raster.transform * (col, row)
                                    right, bottom = raster.transform * (col + tile.shape[1], row + tile.shape[0])
                                    west, south = to_wgs84.transform(left, bottom)
                                    east, north = to_wgs84.transform(right, top)
                                    tiles.append((day, hour, col // 128, row // 128, west, south, east, north,
                                                  tile.shape[1], tile.shape[0],
                                                  "".join(map(str, tile.ravel().tolist())), azimuth, elevation))
                            cursor.execute("""CREATE TEMP TABLE sr_tile_stage(
                                date date,hour_local int,tile_x int,tile_y int,
                                west double precision,south double precision,
                                east double precision,north double precision,
                                width int,height int,bits text,azimuth double precision,elevation double precision
                                ) ON COMMIT DROP""")
                            with cursor.copy("COPY sr_tile_stage FROM STDIN") as incoming_tiles:
                                for record in tiles:
                                    incoming_tiles.write_row(record)
                            cursor.execute(
                                f"""INSERT INTO {tile_cache}
                                   SELECT date,hour_local,tile_x,tile_y,
                                     ST_MakeEnvelope(west,south,east,north,4326),
                                     width,height,bits,azimuth,elevation FROM sr_tile_stage WHERE true
                                   ON CONFLICT(date,hour_local,tile_x,tile_y) DO NOTHING""")
                count += len(incoming)
                if calendar_day is not None:
                    logging.getLogger("shaderoute").info(
                        "%s %02d:00 IST: %s model edge rows written", day, hour, len(incoming))
    with connect() as connection:
        connection.execute(
            f"""DELETE FROM {edge_cache} WHERE date < %s
                AND NOT (EXTRACT(DAY FROM date)=21 AND EXTRACT(YEAR FROM date)=%s)""",
            (today - timedelta(days=2), today.year))
        connection.execute(
            f"""DELETE FROM {tile_cache} WHERE date < %s
                AND NOT (EXTRACT(DAY FROM date)=21 AND EXTRACT(YEAR FROM date)=%s)""",
            (today - timedelta(days=2), today.year))
    return count
