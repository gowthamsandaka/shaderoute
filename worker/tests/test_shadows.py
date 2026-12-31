import numpy as np
import pytest

from shaderoute.shadows import compute_shadow_mask


@pytest.mark.parametrize(
    ("azimuth", "shadow_cell"),
    [(0, (7, 4)), (90, (4, 1)), (180, (1, 4)), (270, (4, 7))],
)
def test_tall_block_casts_shadow_opposite_sun(azimuth, shadow_cell):
    height = np.zeros((9, 9), dtype=np.float32)
    height[4, 4] = 10
    mask = compute_shadow_mask(height, azimuth, 45, resolution_m=2)
    assert mask[shadow_cell] == 1
    assert mask[4, 4] == 1


def test_higher_sun_has_shorter_shadow():
    height = np.zeros((21, 21), dtype=np.float32)
    height[10, 10] = 10
    low = compute_shadow_mask(height, 0, 20, resolution_m=1)
    high = compute_shadow_mask(height, 0, 60, resolution_m=1)
    assert low[18, 10] == 1
    assert high[18, 10] == 0


def test_below_horizon_has_no_direct_sun():
    height = np.zeros((5, 5), dtype=np.float32)
    mask = compute_shadow_mask(height, 180, -5, resolution_m=2)
    assert np.all(mask == 1)
