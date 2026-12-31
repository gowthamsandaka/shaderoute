from datetime import date

from shaderoute.sun import has_direct_sun, solar_position


def test_nighttime_has_no_direct_sun():
    _, elevation = solar_position(date(2026, 12, 21), 0, 13.04, 80.24, "Asia/Kolkata")
    assert not has_direct_sun(elevation)


def test_sun_threshold_is_explicit():
    assert not has_direct_sun(2.9)
    assert has_direct_sun(3.1)
