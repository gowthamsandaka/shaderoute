from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import networkx as nx
import numpy as np
import osmnx as ox
import rasterio
from pyproj import Transformer
from rasterio.transform import rowcol
from shapely.geometry import LineString

from shaderoute.config import DATA_ROOT, load_routes, load_settings
from shaderoute.db import connect
from shaderoute.routes import nearest_graph_node, route_length_m, sample_line
from shaderoute.sun import has_direct_sun, solar_position


def _edge_line(graph: nx.MultiDiGraph, u, v, data: dict) -> LineString:
    geometry = data.get("geometry")
    if geometry is None:
        return LineString([(graph.nodes[u]["x"], graph.nodes[u]["y"]), (graph.nodes[v]["x"], graph.nodes[v]["y"])])
    start = (graph.nodes[u]["x"], graph.nodes[u]["y"])
    end = (graph.nodes[v]["x"], graph.nodes[v]["y"])
    coords = list(geometry.coords)
    forward_error = ((coords[0][0] - start[0]) ** 2 + (coords[0][1] - start[1]) ** 2) + ((coords[-1][0] - end[0]) ** 2 + (coords[-1][1] - end[1]) ** 2)
    reverse_error = ((coords[-1][0] - start[0]) ** 2 + (coords[-1][1] - start[1]) ** 2) + ((coords[0][0] - end[0]) ** 2 + (coords[0][1] - end[1]) ** 2)
    if reverse_error < forward_error:
        coords.reverse()
    return LineString(coords)


def _sample_sun_fraction(line: LineString, raster: rasterio.DatasetReader, shade: np.ndarray) -> float:
    points = sample_line(line, 20)
    project = Transformer.from_crs("EPSG:4326", raster.crs, always_xy=True).transform
    shaded = 0
    for point in points:
        x, y = project(point.x, point.y)
        row, col = rowcol(raster.transform, x, y)
        if 0 <= row < shade.shape[0] and 0 <= col < shade.shape[1]:
            shaded += int(shade[row, col] != 0)
    return 1.0 - shaded / max(1, len(points))


def build_routes(reference_date: date | None = None) -> int:
    settings = load_settings()
    route_config = load_routes()
    graph = ox.load_graphml(DATA_ROOT / "walk.graphml")
    with rasterio.open(DATA_ROOT / "surface_height.tif") as raster:
        surface = raster.read(1)
        reference_date = reference_date or datetime.now(ZoneInfo(str(settings["timezone"]))).date()
        center_lat, center_lon = route_config["routes"][0]["from_lat"], route_config["routes"][0]["from_lon"]
        azimuth, elevation = solar_position(reference_date, int(settings["reference_hour_local"]), center_lat, center_lon, str(settings["timezone"]))
        from shaderoute.shadows import compute_shadow_mask
        reference_shade = compute_shadow_mask(surface, azimuth, elevation, float(settings["grid_resolution_m"]), float(settings["sunrise_elevation_threshold_deg"]), float(settings["shadow_ray_max_distance_m"]))
        for u, v, key, data in graph.edges(keys=True, data=True):
            line = _edge_line(graph, u, v, data)
            length = float(data.get("length", 0) or route_length_m(line))
            data["length"] = length
            sun_fraction = _sample_sun_fraction(line, raster, reference_shade)
            data["shade_weight"] = length * (1.0 + float(settings["shade_route_penalty"]) * sun_fraction)

    records = []
    for trip in route_config["routes"]:
        origin = nearest_graph_node(graph, float(trip["from_lat"]), float(trip["from_lon"]))
        target = nearest_graph_node(graph, float(trip["to_lat"]), float(trip["to_lon"]))
        for variant, weight in (("fastest", "length"), ("shade", "shade_weight")):
            try:
                nodes = nx.shortest_path(graph, origin, target, weight=weight)
            except (nx.NetworkXNoPath, nx.NodeNotFound) as exc:
                raise RuntimeError(f"No {variant} walking route for trip {trip['trip_id']}") from exc
            coords = []
            length = 0.0
            for u, v in zip(nodes, nodes[1:]):
                edge_options = graph.get_edge_data(u, v)
                edge = min(edge_options.values(), key=lambda item: float(item.get(weight, item.get("length", 0))))
                line = _edge_line(graph, u, v, edge)
                segment = list(line.coords)
                if coords and coords[-1] == segment[0]:
                    segment = segment[1:]
                coords.extend(segment)
                length += float(edge.get("length", 0) or route_length_m(line))
            line = LineString(coords)
            speed_m_min = float(settings["walking_speed_kmh"]) * 1000 / 60
            route_id = f"{trip['trip_id']}__{variant}"
            records.append((route_id, trip, variant, line, length, length / speed_m_min))

    spacing = float(settings["route_sample_spacing_m"])
    with connect() as connection:
        for route_id, trip, variant, line, length, walking_minutes in records:
            connection.execute("DELETE FROM routes WHERE route_id=%s", (route_id,))
            connection.execute(
                """INSERT INTO routes(route_id,trip_id,name,from_label,to_label,variant,length_m,walking_minutes,geom)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,ST_SetSRID(ST_GeomFromText(%s),4326))""",
                (route_id, trip["trip_id"], trip["name"], trip["from_label"], trip["to_label"], variant,
                 length, walking_minutes, line.wkt),
            )
            points = sample_line(line, spacing)
            with connection.cursor() as cursor:
                cursor.executemany(
                    """INSERT INTO route_points(route_id,seq,lat,lon,geom)
                VALUES (%s,%s,%s,%s,ST_SetSRID(ST_MakePoint(%s,%s),4326))""",
                [(route_id, seq, point.y, point.x, point.x, point.y) for seq, point in enumerate(points)],
            )
    return sum(len(sample_line(record[3], spacing)) for record in records)


def compute_summaries(scenario: str, for_date: date | None = None) -> int:
    settings = load_settings()
    timezone = ZoneInfo(str(settings["timezone"]))
    with connect() as connection:
        routes = connection.execute("SELECT route_id,trip_id,variant,walking_minutes FROM routes").fetchall()
        route_rows = {row[0]: row for row in routes}
        point_rows = connection.execute(
            """SELECT p.route_id,p.seq,p.lat,p.lon,r.trip_id,r.variant,r.walking_minutes
               FROM route_points p JOIN routes r USING(route_id) ORDER BY p.route_id,p.seq"""
        ).fetchall()
        weather = connection.execute(
            """SELECT ts,temperature,apparent_temperature,cloud_cover,uv_index
               FROM weather_hourly WHERE scenario=%s ORDER BY ts""", (scenario,)
        ).fetchall()
    if not weather:
        raise RuntimeError(f"No weather records found for scenario {scenario}")
    if for_date is not None:
        weather = [row for row in weather if row[0].astimezone(timezone).date() == for_date]
    if not weather:
        raise RuntimeError(f"No {scenario} weather data on {for_date}")

    project = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    center_lat = sum(row[2] for row in point_rows) / max(1, len(point_rows))
    center_lon = sum(row[3] for row in point_rows) / max(1, len(point_rows))
    processed = 0
    with rasterio.open(DATA_ROOT / "surface_height.tif") as raster:
        heights = raster.read(1)
        for ts, temperature, apparent, cloud, uv in weather:
            local_ts = ts.astimezone(timezone)
            hour = local_ts.hour
            if not 6 <= hour <= 18:
                continue
            azimuth, elevation = solar_position(local_ts.date(), hour, center_lat, center_lon, str(settings["timezone"]))
            if has_direct_sun(elevation, float(settings["sunrise_elevation_threshold_deg"])):
                from shaderoute.shadows import compute_shadow_mask
                shade = compute_shadow_mask(heights, azimuth, elevation, float(settings["grid_resolution_m"]), float(settings["sunrise_elevation_threshold_deg"]), float(settings["shadow_ray_max_distance_m"]))
            else:
                shade = np.ones(heights.shape, dtype=np.uint8)
            values_by_route: dict[str, list[tuple[int, bool]]] = {}
            for route_id, seq, lat, lon, *_ in point_rows:
                x, y = project.transform(lon, lat)
                row, col = rowcol(raster.transform, x, y)
                if not (0 <= row < shade.shape[0] and 0 <= col < shade.shape[1]):
                    raise RuntimeError(f"Route point {route_id}/{seq} falls outside the height grid")
                values_by_route.setdefault(route_id, []).append((seq, bool(shade[row, col])))
            with connect() as connection:
                for route_id, values in values_by_route.items():
                    route = route_rows[route_id]
                    shade_fraction = sum(value for _, value in values) / len(values)
                    walking_minutes = float(route[3])
                    sun_minutes = walking_minutes * (1 - shade_fraction)
                    heat_sun_minutes = sun_minutes if apparent is not None and apparent >= float(settings["heat_apparent_temperature_threshold_c"]) else 0.0
                    connection.execute(
                        """INSERT INTO route_hour_summary
                        (route_id,trip_id,variant,scenario,date,hour_local,shade_fraction,walking_minutes,
                         sun_minutes,heat_sun_minutes,temperature,apparent_temperature,cloud_cover,uv_index,sun_elevation)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT(route_id,scenario,date,hour_local) DO UPDATE SET
                          shade_fraction=excluded.shade_fraction,walking_minutes=excluded.walking_minutes,
                          sun_minutes=excluded.sun_minutes,heat_sun_minutes=excluded.heat_sun_minutes,
                          temperature=excluded.temperature,apparent_temperature=excluded.apparent_temperature,
                          cloud_cover=excluded.cloud_cover,uv_index=excluded.uv_index,
                          sun_elevation=excluded.sun_elevation,updated_at=now()""",
                        (route_id, route[1], route[2], scenario, local_ts.date(), hour, shade_fraction,
                         walking_minutes, sun_minutes, heat_sun_minutes, temperature, apparent, cloud, uv, elevation),
                    )
                    with connection.cursor() as cursor:
                        cursor.executemany(
                            """INSERT INTO point_shade(route_id,seq,scenario,date,hour_local,shaded)
                        VALUES (%s,%s,%s,%s,%s,%s)
                        ON CONFLICT(route_id,seq,scenario,date,hour_local) DO UPDATE SET shaded=excluded.shaded""",
                        [(route_id, seq, scenario, local_ts.date(), hour, shaded) for seq, shaded in values],
                    )
                    processed += 1
    return processed
