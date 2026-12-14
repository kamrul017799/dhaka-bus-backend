"""
app/buses/schemas.py - data shapes for the buses endpoints.

PURPOSE
    BusIn checks new or changed buses. BusStopsIn checks a bus's stop list
    (stop ids in travel order, at least 2). BusDetailOut returns a bus with
    every stop in order, including its coordinates - ready for the map.

HOW IT CONNECTS
    Used by app/buses/routes.py. Reuses StopOut from app/stops/schemas.py.
"""
from apiflask import Schema
from apiflask.fields import Boolean, Float, Integer, List, Nested, String
from apiflask.validators import Length, OneOf

from app.stops.schemas import StopOut


class BusIn(Schema):
    name = String(required=True, validate=Length(min=2, max=100), metadata={"example": "BRTC"})
    route_label = String(required=True, validate=Length(min=2, max=200), metadata={"example": "Mirpur 10 - Motijheel"})
    transport_type = String(load_default="bus", validate=OneOf(["bus", "metro"]))
    is_bidirectional = Boolean(load_default=True)
    is_active = Boolean(load_default=True)


class BusOut(Schema):
    id = Integer()
    name = String()
    route_label = String()
    transport_type = String()
    is_bidirectional = Boolean()
    is_active = Boolean()


class RouteStopOut(Schema):
    sequence = Integer()
    distance_to_next_km = Float()
    stop = Nested(StopOut)


class BusDetailOut(BusOut):
    route_stops = List(Nested(RouteStopOut))


class BusStopsIn(Schema):
    stop_ids = List(Integer(), required=True, validate=Length(min=2), metadata={"example": [1, 2, 3]})