from shaderoute.load_osm import _bbox_from_bounds, _bounds_from_bbox


def test_osmnx_bbox_is_west_south_east_north():
    bounds = (13.0, 80.1, 13.2, 80.3)
    bbox = (80.1, 13.0, 80.3, 13.2)
    assert _bbox_from_bounds(bounds) == bbox
    assert _bounds_from_bbox(bbox) == bounds
