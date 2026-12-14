"""
app/stops/schemas.py - data shapes for the stops endpoints.

PURPOSE
    StopIn checks every new or changed stop BEFORE it reaches the database.
    The latitude/longitude limits cover Dhaka, so swapped or wrong
    coordinates are rejected with 422. StopOut is what the API sends back.

HOW IT CONNECTS
    Used by app/stops/routes.py (@bp.input / @bp.output) and by
    app/buses/schemas.py (a bus's stops are shown with StopOut).
"""
from apiflask import Schema
from apiflask.fields import Float, Integer, String
from apiflask.validators import Length, Range


class StopIn(Schema):
    name_en = String(required=True, validate=Length(min=2, max=100), metadata={"example": "Banani"})
    name_bn = String(load_default=None, allow_none=True, validate=Length(max=100))
    latitude = Float(required=True, validate=Range(min=23.6, max=24.0), metadata={"example": 23.7937})
    longitude = Float(required=True, validate=Range(min=90.2, max=90.6), metadata={"example": 90.4066})
    area = String(load_default=None, allow_none=True, validate=Length(max=100))


class StopOut(Schema):
    id = Integer()
    name_en = String()
    name_bn = String()
    latitude = Float()
    longitude = Float()
    area = String()


class StopQuery(Schema):
    q = String(load_default=None, metadata={"description": "Part of a stop name, English or Bangla"})
    limit = Integer(load_default=100, validate=Range(min=1, max=500))

class AutocompleteQuery(Schema):
    q = String(required=True, validate=Length(min=2), metadata={"description": "At least 2 letters; small typos are OK"})
    limit = Integer(load_default=8, validate=Range(min=1, max=20))