"""
app/stats/schemas.py - the shape of the admin dashboard numbers.

HOW IT CONNECTS
    Used by app/stats/routes.py; read by the React dashboard charts (Day 8).
"""
from apiflask import Schema
from apiflask.fields import Integer, List, Nested, String


class TotalsOut(Schema):
    stops = Integer()
    buses = Integer()
    active_buses = Integer()
    users = Integer()
    searches = Integer()
    open_reports = Integer()


class TopSearchOut(Schema):
    from_stop = String()
    to_stop = String()
    count = Integer()


class DayCountOut(Schema):
    date = String(metadata={"example": "2026-12-14"})
    count = Integer()


class StatsOut(Schema):
    totals = Nested(TotalsOut)
    top_searches = List(Nested(TopSearchOut))
    searches_last_7_days = List(Nested(DayCountOut))