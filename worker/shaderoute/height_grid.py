from __future__ import annotations

import json
import re
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from affine import Affine
from rasterio.features import rasterize
from rasterio.transform import from_origin

from shaderoute.config import DATA_ROOT, configuration_fingerprint, load_settings
from shaderoute.load_canopy import download_canopy
from shaderoute.load_osm import load_osm


def _number(value: object) -> float | None:
    if value is None:
        return None
    match = re.search(r"[-+]?[0-9]*\.?[0-9]+", str(value))
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def building_height(record: dict, default_m: float = 9.0, floor_m: float = 3.2) -> tuple[float, str]:
    explicit = _number(record.get("height"))
    if explicit is not None and explicit > 0:
        return explicit, "height_tag"
    levels = _number(record.get("building:levels", record.get("building_levels")))
    if levels is not None and levels > 0:
        return levels * floor_m, "building_levels"
    return default_m, "default"


def build_height_grid(include_canopy: bool = True) -> tuple[Path, dict]:
    settings = load_settings()
    _, buildings_path, bounds = load_osm()
    if include_canopy:
        download_canopy(bounds, float(settings["grid_resolution_m"]), DATA_ROOT / "canopy.tif")
    south, west, north, east = bounds
    import rasterio.warp
    transformer = rasterio.warp.transform_bounds("EPSG:4326", "EPSG:3857", west, south, east, north, densify_pts=21)
    xmin, ymin, xmax, ymax = transformer
    resolution = float(settings["grid_resolution_m"])
    width = int(np.ceil((xmax - xmin) / resolution))
    height = int(np.ceil((ymax - ymin) / resolution))
    transform = from_origin(xmin, ymax, resolution, resolution)

    buildings = gpd.read_file(buildings_path).to_crs("EPSG:3857")
    default_height = float(settings.get("default_building_height_m", 9.0))
    floor_height = float(settings.get("building_level_height_m", 3.2))
    counts = {"height_tag": 0, "building_levels": 0, "default": 0}
    shapes = []
    modeled_heights = []
    height_methods = []
    for record in buildings.to_dict("records"):
        value, method = building_height(record, default_height, floor_height)
        modeled_heights.append(value)
        height_methods.append(method)
        geometry = record.get("geometry")
        if geometry is None or geometry.is_empty:
            continue
        counts[method] += 1
        shapes.append((geometry, value))
    buildings["model_height_m"] = modeled_heights
    buildings["height_method"] = height_methods
    buildings.to_crs("EPSG:4326").to_file(DATA_ROOT / "modeled_buildings.geojson", driver="GeoJSON")
    # Rasterize low-to-high so overlapping footprints retain the maximum height.
    shapes.sort(key=lambda item: item[1])
    building_grid = rasterize(shapes, out_shape=(height, width), transform=transform, fill=0, dtype="float32")
    canopy_grid = np.zeros_like(building_grid)
    if include_canopy:
        canopy_grid = read_canopy_grid(building_grid, transform)
    surface = np.maximum(building_grid, canopy_grid)
    suffix = "" if include_canopy else "_nocanopy"
    output = DATA_ROOT / f"surface_height{suffix}.tif"
    with rasterio.open(
        output, "w", driver="GTiff", height=height, width=width,
        count=1, dtype="float32", crs="EPSG:3857", transform=transform,
        nodata=0, compress="deflate", tiled=True,
    ) as raster:
        raster.write(surface, 1)
    total = max(1, sum(counts.values()))
    metadata = {
        "model_version": 1,
        "configuration_fingerprint": configuration_fingerprint(),
        "grid_path": str(output), "resolution_m": resolution,
        "bounds_epsg3857": [xmin, ymin, xmax, ymax], "shape": [height, width],
        "buildings_total": sum(counts.values()), "building_height_methods": counts,
        "building_height_method_pct": {key: value * 100 / total for key, value in counts.items()},
        "canopy_nonzero_fraction": float(np.count_nonzero(canopy_grid) / canopy_grid.size),
        "surface_nonzero_fraction": float(np.count_nonzero(surface) / surface.size),
        "surface_max_height_m": float(surface.max(initial=0)),
    }
    (DATA_ROOT / f"height_grid_metadata{suffix}.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return output, metadata


def read_canopy_grid(building_grid: np.ndarray, transform: Affine) -> np.ndarray:
    canopy_grid = np.zeros_like(building_grid)
    with rasterio.open(DATA_ROOT / "canopy.tif") as canopy:
        height, width = building_grid.shape
        if canopy.shape == (height, width) and canopy.transform == transform:
            canopy_grid = canopy.read(1).astype("float32")
            if canopy.nodata is not None:
                canopy_grid[canopy_grid == canopy.nodata] = 0
        else:
            from rasterio.warp import reproject, Resampling
            reproject(
                source=rasterio.band(canopy, 1), destination=canopy_grid,
                src_transform=canopy.transform, src_crs=canopy.crs,
                dst_transform=transform, dst_crs="EPSG:3857",
                resampling=Resampling.max, src_nodata=canopy.nodata, dst_nodata=0,
            )
    return canopy_grid
