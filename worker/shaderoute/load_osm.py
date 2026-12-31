from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import osmnx as ox

from shaderoute.config import DATA_ROOT, load_routes, load_settings
from shaderoute.routes import route_bounds


def _bbox_from_bounds(bounds: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    south, west, north, east = bounds
    return west, south, east, north


def _bounds_from_bbox(bbox: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    west, south, east, north = bbox
    return south, west, north, east


def load_osm() -> tuple[Path, Path, tuple[float, float, float, float]]:
    routes = load_routes()["routes"]
    settings = load_settings()
    coords = []
    for route in routes:
        coords.extend(((route["from_lat"], route["from_lon"]), (route["to_lat"], route["to_lon"])))
    south, west, north, east = route_bounds(coords, float(settings["area_buffer_m"]))
    bbox = _bbox_from_bounds((south, west, north, east))
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    graph_path = DATA_ROOT / "walk.graphml"
    buildings_path = DATA_ROOT / "buildings.geojson"
    metadata_path = DATA_ROOT / "osm_metadata.json"
    if graph_path.is_file() and buildings_path.is_file() and metadata_path.is_file():
        cached = json.loads(metadata_path.read_text(encoding="utf-8"))
        cached_bbox = tuple(cached["bbox_west_south_east_north"])
        if cached_bbox == bbox:
            return graph_path, buildings_path, _bounds_from_bbox(cached_bbox)

    graph = ox.graph_from_bbox(bbox=bbox, network_type="walk", simplify=True, retain_all=False)
    ox.save_graphml(graph, graph_path)
    buildings = ox.features_from_bbox(bbox=bbox, tags={"building": True})
    buildings = buildings[buildings.geometry.geom_type.isin(["Polygon", "MultiPolygon"])].copy()
    if buildings.empty:
        raise RuntimeError("OpenStreetMap returned no building footprints for the configured area")
    buildings.reset_index(drop=True).to_file(buildings_path, driver="GeoJSON")
    metadata = {
        "source": "OpenStreetMap",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "bbox_west_south_east_north": bbox,
        "walking_nodes": len(graph.nodes),
        "walking_edges": len(graph.edges),
        "building_footprints": len(buildings),
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return graph_path, buildings_path, (south, west, north, east)
