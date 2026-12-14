"""
app/favorites/schemas.py - data shapes for favorites.

PURPOSE
    FavoriteIn: the two stop ids to save. FavoriteOut: the saved trip with
    both stops (names + coordinates), so React can show it and re-run the search.

HOW IT CONNECTS
    Used by app/favorites/routes.py; reuses StopOut from app/stops/schemas.py.
"""
from apiflask import Schema
from apiflask.fields import DateTime, Integer, Nested

from app.stops.schemas import StopOut


class FavoriteIn(Schema):
    from_stop_id = Integer(required=True, metadata={"example": 1})
    to_stop_id = Integer(required=True, metadata={"example": 14})


class FavoriteOut(Schema):
    id = Integer()
    from_stop = Nested(StopOut)
    to_stop = Nested(StopOut)
    created_at = DateTime()