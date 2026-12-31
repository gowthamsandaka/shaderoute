from __future__ import annotations

import math

import numpy as np
from numba import njit, prange


@njit(parallel=True, cache=True)
def _ray_march(height: np.ndarray, azimuth_deg: float, elevation_deg: float, resolution_m: float, max_distance_m: float) -> np.ndarray:
    rows, cols = height.shape
    result = np.zeros((rows, cols), dtype=np.uint8)
    azimuth = math.radians(azimuth_deg)
    elevation = math.radians(elevation_deg)
    dx = math.sin(azimuth)
    dy = -math.cos(azimuth)
    steps = int(math.ceil(max_distance_m / resolution_m))
    for flat_index in prange(rows * cols):
        row = flat_index // cols
        col = flat_index - row * cols
        if height[row, col] > 0:
            result[row, col] = 1
            continue
        for step in range(1, steps + 1):
            sample_col = int(round(col + dx * step))
            sample_row = int(round(row + dy * step))
            if sample_col < 0 or sample_col >= cols or sample_row < 0 or sample_row >= rows:
                break
            blocker = height[sample_row, sample_col]
            distance = step * resolution_m
            if blocker > distance * math.tan(elevation):
                result[row, col] = 1
                break
    return result


def compute_shadow_mask(height: np.ndarray, azimuth_deg: float, elevation_deg: float, resolution_m: float = 2.0, minimum_sun_elevation_deg: float = 3.0, max_distance_m: float = 150.0) -> np.ndarray:
    """Return 1 for shade/no direct sun and 0 for direct sun at each grid cell."""
    if height.ndim != 2 or not np.issubdtype(height.dtype, np.number):
        raise ValueError("height must be a two-dimensional numeric grid")
    if resolution_m <= 0 or max_distance_m <= 0:
        raise ValueError("resolution_m and max_distance_m must be positive")
    if elevation_deg <= minimum_sun_elevation_deg:
        return np.ones(height.shape, dtype=np.uint8)
    diagonal = math.hypot(height.shape[0], height.shape[1]) * resolution_m
    return _ray_march(np.ascontiguousarray(height, dtype=np.float32), azimuth_deg, elevation_deg, resolution_m, min(max_distance_m, diagonal))
