import numpy as np

from shaderoute.load_canopy import _merge_tile


def test_tile_merge_preserves_zero_height_and_uses_max_for_overlap():
    destination = np.array([[255, 0, 4]], dtype=np.uint8)
    tile = np.array([[0, 2, 255]], dtype=np.uint8)
    _merge_tile(destination, tile)
    assert destination.tolist() == [[0, 2, 4]]
