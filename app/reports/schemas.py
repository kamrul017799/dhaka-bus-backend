"""
app/reports/schemas.py - data shapes for reports.

PURPOSE
    ReportIn: what a passenger sends (type, message 10-500 characters, optional bus).
    ReportStatusIn: what an admin sends (the new status).
    ReportOut: a report with who sent it and which bus, for both sides.

HOW IT CONNECTS
    Used by app/reports/routes.py.
"""
from apiflask import Schema
from apiflask.fields import DateTime, Integer, Nested, String
from apiflask.validators import Length, OneOf

REPORT_TYPES = ["wrong_info", "overcharging"]
REPORT_STATUSES = ["open", "reviewed", "closed"]


class ReportIn(Schema):
    type = String(required=True, validate=OneOf(REPORT_TYPES), metadata={"example": "overcharging"})
    message = String(required=True, validate=Length(min=10, max=500), metadata={"example": "Conductor asked Tk 40 for Mirpur 10 to Farmgate."})
    bus_id = Integer(load_default=None, allow_none=True)


class ReportStatusIn(Schema):
    status = String(required=True, validate=OneOf(REPORT_STATUSES), metadata={"example": "reviewed"})


class ReportQuery(Schema):
    status = String(load_default=None, validate=OneOf(REPORT_STATUSES))


class ReportUserOut(Schema):
    id = Integer()
    name = String()
    email = String()


class ReportBusOut(Schema):
    id = Integer()
    name = String()
    route_label = String()


class ReportOut(Schema):
    id = Integer()
    type = String()
    message = String()
    status = String()
    created_at = DateTime()
    user = Nested(ReportUserOut)
    bus = Nested(ReportBusOut, allow_none=True)