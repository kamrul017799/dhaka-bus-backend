"""Unit tests for the fare rules (app/search/fare.py)."""
from app.search.fare import ride_fare


def test_short_ride_pays_the_minimum():
    assert ride_fare(1.0, rate=2.70, minimum=10) == 10


def test_fare_is_km_times_rate_rounded():
    assert ride_fare(10.0, rate=2.70, minimum=10) == 27
    assert ride_fare(5.9, rate=2.70, minimum=10) == 16  # 15.93 -> 16


def test_zero_km_still_pays_the_minimum():
    assert ride_fare(0, rate=2.70, minimum=10) == 10