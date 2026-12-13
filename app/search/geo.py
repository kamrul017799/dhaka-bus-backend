"""
app/search/geo.py - distance between two points on Earth.

PURPOSE
    Fares are distance x rate, so we need the km between stops. This file
    gives the straight-line distance from two GPS coordinates.

HOW IT CONNECTS
    - app/cli.py (flask seed) uses it when OSRM road distances are not used
      or fail, and stores the result in route_stops.distance_to_next_km.
    - The admin API (Day 3) uses it when a bus's stop list is changed.
    - It has no Flask or database code, so tests can call it directly.
"""
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Straight-line ("as the bird flies") distance in km, using the Haversine formula.

    Real roads are longer, which is why the seed command prefers OSRM road
    distances and uses this only as a fallback.
    """
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))