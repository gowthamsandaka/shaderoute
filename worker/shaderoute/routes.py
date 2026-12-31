from __future__ import annotations

import math
from typing import Iterable

from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.ops import transform as transform_geometry

METRIC_CRS = "EPSG:32644"  # UTM zone 44N, appropriate for Chennai.


def nearest_graph_node(graph, latitude: float, longitude: float):
    node_ids = list(graph.nodes)
    if not node_ids:
        raise ValueError("The walking graph has no nodes")
    source_crs = graph.graph.get("crs", "EPSG:4326")
    to_metric = Transformer.from_crs(source_crs, METRIC_CRS, always_xy=True)
    target_x, target_y = to_metric.transform(longitude, latitude)
    nearest_id = None
    nearest_distance = float("inf")
    for node_id in node_ids:
        node = graph.nodes[node_id]
        x, y = to_metric.transform(float(node["x"]), float(node["y"]))
        distance = (x - target_x) ** 2 + (y - target_y) ** 2
        if distance < nearest_distance:
            nearest_id, nearest_distance = node_id, distance
    return nearest_id


def sample_line(line: LineString, spacing_m: float, source_crs: str = "EPSG:4326") -> list[Point]:
    if spacing_m <= 0:
        raise ValueError("spacing_m must be positive")
    to_metric = Transformer.from_crs(source_crs, METRIC_CRS, always_xy=True).transform
    to_wgs84 = Transformer.from_crs(METRIC_CRS, "EPSG:4326", always_xy=True).transform
    metric_line = transform_geometry(to_metric, line)
    count = max(1, int(math.ceil(metric_line.length / spacing_m)))
    return [transform_geometry(to_wgs84, metric_line.interpolate(min(i * spacing_m, metric_line.length))) for i in range(count + 1)]


def route_length_m(line: LineString, source_crs: str = "EPSG:4326") -> float:
    projector = Transformer.from_crs(source_crs, METRIC_CRS, always_xy=True).transform
    return float(transform_geometry(projector, line).length)


def route_bounds(points: Iterable[tuple[float, float]], buffer_m: float = 150.0) -> tuple[float, float, float, float]:
    coords = list(points)
    if not coords:
        raise ValueError("At least one coordinate is required")
    latitudes, longitudes = zip(*coords)
    mean_lat = sum(latitudes) / len(latitudes)
    lat_pad = buffer_m / 111_320
    lon_pad = buffer_m / (111_320 * math.cos(math.radians(mean_lat)))
    return min(latitudes) - lat_pad, min(longitudes) - lon_pad, max(latitudes) + lat_pad, max(longitudes) + lon_pad
