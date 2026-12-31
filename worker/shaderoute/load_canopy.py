from __future__ import annotations

import io
import json
import math
from pathlib import Path
from urllib.parse import urljoin

import geopandas as gpd
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import rasterio
import requests
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject
from rasterio.windows import Window, from_bounds as window_from_bounds

from shaderoute.config import DATA_ROOT, load_settings


def _index_frame(
    url: str,
    bbox_wgs84: tuple[float, float, float, float],
    bbox_3857: tuple[float, float, float, float],
) -> gpd.GeoDataFrame:
    response = requests.get(url, timeout=90)
    response.raise_for_status()
    parquet = io.BytesIO(response.content)
    try:
        return gpd.read_parquet(parquet, bbox=bbox_wgs84)
    except (TypeError, ValueError, OSError):
        # Older GeoPandas versions may not support bbox filtering on this parquet.
        parquet.seek(0)
        frame = gpd.read_parquet(parquet)
        if frame.crs is not None and "geometry" in frame:
            frame = frame.to_crs("EPSG:3857")
            from shapely.geometry import box
            frame = frame[frame.intersects(box(*bbox_3857))]
        return frame


def _cog_url(value: str, base: str) -> str:
    value = str(value)
    if value.startswith(("http://", "https://", "/vsi")):
        return value
    return urljoin(base, value.lstrip("/"))


def _acquisition_metadata(url: str, quadkeys: list[str]) -> dict:
    response = requests.get(url, timeout=90)
    response.raise_for_status()
    table = pq.read_table(io.BytesIO(response.content), columns=["quadkey", "acq_start", "acq_end", "acq_n"])
    matches = table.filter(pc.is_in(table["quadkey"], value_set=pa.array(sorted(set(quadkeys)), type=pa.string())))
    rows = matches.to_pylist()
    if len(rows) != len(set(quadkeys)):
        found = {row["quadkey"] for row in rows}
        raise RuntimeError(f"Missing CHM acquisition dates for tiles: {sorted(set(quadkeys) - found)}")
    starts = [row["acq_start"] for row in rows if row["acq_start"]]
    ends = [row["acq_end"] for row in rows if row["acq_end"]]
    if not starts or not ends:
        raise RuntimeError("CHM acquisition-date index contains no usable dates for the selected tiles")
    return {
        "acquisition_window": f"{min(starts)} to {max(ends)}",
        "tile_acquisition_dates": {row["quadkey"]: {"start": row["acq_start"], "end": row["acq_end"], "count": row["acq_n"]} for row in rows},
    }


def _merge_tile(destination: np.ndarray, tile: np.ndarray, nodata: int = 255) -> None:
    if destination.shape != tile.shape:
        raise ValueError("Canopy destination and tile must have matching shapes")
    valid = tile != nodata
    existing = destination[valid]
    destination[valid] = np.maximum(np.where(existing == nodata, 0, existing), tile[valid])


def download_canopy(bounds_wgs84: tuple[float, float, float, float], resolution_m: float, output_path: Path) -> dict:
    """Stream only canopy pixels overlapping the requested projected area."""
    metadata_path = DATA_ROOT / "canopy_metadata.json"
    south, west, north, east = bounds_wgs84
    project = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    xmin, ymin = project.transform(west, south)
    xmax, ymax = project.transform(east, north)
    if output_path.is_file() and metadata_path.is_file():
        cached = json.loads(metadata_path.read_text(encoding="utf-8"))
        if (cached.get("resolution_m") == resolution_m
                and cached.get("bounds_epsg3857") == [xmin, ymin, xmax, ymax]
                and cached.get("nodata_sentinel") == 255):
            if "acquisition_window" not in cached:
                settings = load_settings()
                quadkeys = [Path(tile).stem for tile in cached["tiles_used"]]
                cached.update(_acquisition_metadata(str(settings["canopy_acquisition_url"]), quadkeys))
                metadata_path.write_text(json.dumps(cached, indent=2), encoding="utf-8")
            return cached
    settings = load_settings()
    width = math.ceil((xmax - xmin) / resolution_m)
    height = math.ceil((ymax - ymin) / resolution_m)
    target_transform = from_origin(xmin, ymax, resolution_m, resolution_m)
    bbox_3857 = (xmin, ymin, xmax, ymax)
    index_url = str(settings["canopy_index_url"])
    index = _index_frame(index_url, (west, south, east, north), bbox_3857)
    if index.empty:
        raise RuntimeError("The CHM v2 tile index returned no tiles over the configured Chennai area")

    url_column = "cog_url" if "cog_url" in index.columns else next((c for c in index.columns if "url" in c.lower()), None)
    if not url_column:
        raise RuntimeError(f"CHM tile index has no COG URL column: {list(index.columns)}")
    base = str(settings["canopy_bucket_url"])
    destination = np.full((height, width), 255, dtype=np.uint8)
    used_tiles: list[str] = []
    for tile_url_value in index[url_column].dropna().astype(str).unique():
        url = _cog_url(tile_url_value, base)
        raster_url = url if url.startswith("/vsi") else f"/vsicurl/{url}"
        with rasterio.open(raster_url) as source:
            if source.crs is None:
                raise RuntimeError(f"Canopy COG has no CRS: {url}")
            source_window = window_from_bounds(xmin, ymin, xmax, ymax, source.transform)
            source_window = source_window.round_offsets().round_lengths().intersection(
                Window(0, 0, source.width, source.height)
            )
            source_data = source.read(1, window=source_window)
            source_transform = source.window_transform(source_window)
            tile_data = np.full_like(destination, 255)
            reproject(
                source=source_data,
                destination=tile_data,
                src_transform=source_transform,
                src_crs=source.crs,
                dst_transform=target_transform,
                dst_crs="EPSG:3857",
                resampling=Resampling.max,
                src_nodata=source.nodata,
                dst_nodata=255,
            )
            _merge_tile(destination, tile_data)
        used_tiles.append(url.rsplit("/", 1)[-1])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(
        output_path, "w", driver="GTiff", height=height, width=width,
        count=1, dtype="uint8", crs="EPSG:3857", transform=target_transform,
        nodata=255, compress="deflate", tiled=True,
    ) as target:
        target.write(destination, 1)
    valid_pixels = destination != 255
    valid_count = int(np.count_nonzero(valid_pixels))
    if not valid_count:
        raise RuntimeError("The CHM COGs did not provide any pixels for the configured area")
    quadkeys = [str(value) for value in index["quadkey"].dropna().unique()]
    acquisition = _acquisition_metadata(str(settings["canopy_acquisition_url"]), quadkeys)
    metadata = {
        "source": "Meta / WRI DINOv3 Global Canopy Height Map v2",
        "license": "CC BY 4.0",
        "bounds_epsg3857": [xmin, ymin, xmax, ymax],
        "resolution_m": resolution_m,
        "nodata_sentinel": 255,
        "shape": [height, width],
        "tiles_used": used_tiles,
        **acquisition,
        "canopy_coverage_fraction": valid_count / destination.size,
        "canopy_nonzero_fraction": float(np.count_nonzero((destination > 0) & valid_pixels) / valid_count),
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata
