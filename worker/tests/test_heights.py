from shaderoute.height_grid import building_height


def test_explicit_height_takes_precedence():
    assert building_height({"height": "12 m", "building:levels": "5"}) == (12.0, "height_tag")


def test_levels_are_used_when_height_is_missing():
    assert building_height({"building:levels": "4"}) == (12.8, "building_levels")


def test_default_is_reportable_when_osm_has_no_height_tags():
    assert building_height({}) == (9.0, "default")
