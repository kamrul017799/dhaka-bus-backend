"""
app/search/schemas.py - data shapes for the search endpoint.

PURPOSE
    SearchQuery checks ?from_stop=&to_stop=. SearchOut is the exact JSON the
    React app receives: up to 5 route options, each with its rides, transfer
    stops, km, fare and every stop with coordinates (for the map, Day 7).

HOW IT CONNECTS
    Used by app/search/routes.py. Reuses StopOut from app/stops/schemas.py.
"""
from apiflask import Schema
from apiflask.fields import Float, Integer, List, Nested, String

from app.stops.schemas import StopOut


class SearchQuery(Schema):
    from_stop = Integer(required=True, metadata={"description": "Start stop id", "example": 1})
    to_stop = Integer(required=True, metadata={"description": "Destination stop id", "example": 14})


class RideOut(Schema):
    bus_id = Integer()
    bus_name = String()
    route_label = String()
    from_stop = String()
    to_stop = String()
    distance_km = Float()
    fare = Integer()
    stops = List(Nested(StopOut), metadata={"description": "Every stop of this ride, in order"})


class RouteOptionOut(Schema):
    rank = Integer()
    transfers = Integer()
    transfer_stops = List(String())
    total_distance_km = Float()
    total_fare = Integer()
    rides = List(Nested(RideOut))


class SearchOut(Schema):
    from_stop = Nested(StopOut)
    to_stop = Nested(StopOut)
    count = Integer()
    message = String()
    routes = List(Nested(RouteOptionOut))