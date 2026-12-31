from datetime import date
from pathlib import Path

import numpy as np
import rasterio

from shaderoute.config import DATA_ROOT, load_settings
from shaderoute.shadows import compute_shadow_mask
from shaderoute.sun import solar_position
from shaderoute.weather import route_center


def export_shadow_images(replay_day: date) -> None:
    settings = load_settings()
    latitude, longitude = route_center()
    output = Path("/app/docs/screenshots")
    output.mkdir(parents=True, exist_ok=True)
    with rasterio.open(DATA_ROOT / "surface_height.tif") as raster:
        heights = raster.read(1)
        for hour in (8, 12, 16):
            azimuth, elevation = solar_position(
                replay_day, hour, latitude, longitude, str(settings["timezone"])
            )
            shade = compute_shadow_mask(
                heights, azimuth, elevation, float(settings["grid_resolution_m"]),
                float(settings["sunrise_elevation_threshold_deg"]),
                float(settings["shadow_ray_max_distance_m"]),
            )
            rgb = np.where(shade[..., None] == 1, [40, 120, 210], [245, 150, 45]).astype("uint8")
            filename = output / f"shadow-{replay_day}-{hour:02d}.png"
            with rasterio.open(
                filename, "w", driver="PNG", width=raster.width, height=raster.height,
                count=3, dtype="uint8",
            ) as image:
                image.write(rgb.transpose(2, 0, 1))
