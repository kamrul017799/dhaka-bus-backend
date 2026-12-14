"""
app/reports/routes.py - the reports endpoints.

    POST  /api/reports          send a report                     logged in
    GET   /api/reports/mine     my reports and their status       logged in
    GET   /api/reports          all reports (?status=open)        admin
    PATCH /api/reports/<id>     change status, emails the user    admin

HOW IT CONNECTS
    routes -> schemas.py -> service.py -> Report model; service emails via app/email.py.
"""
from apiflask import APIBlueprint

from app.auth.security import token_auth
from app.reports import service
from app.reports.schemas import ReportIn, ReportOut, ReportQuery, ReportStatusIn

bp = APIBlueprint("reports", __name__, url_prefix="/api/reports", tag="Reports")


@bp.post("")
@bp.auth_required(token_auth)
@bp.input(ReportIn, arg_name="data")
@bp.output(ReportOut, status_code=201)
@bp.doc(summary="Report wrong information or overcharging", responses=[404, 422])
def create_report(data):
    return service.create_report(token_auth.current_user, data)


@bp.get("/mine")
@bp.auth_required(token_auth)
@bp.output(ReportOut(many=True))
@bp.doc(summary="My reports and their status")
def my_reports():
    return service.my_reports(token_auth.current_user)


@bp.get("")
@bp.auth_required(token_auth, roles=["admin"])
@bp.input(ReportQuery, location="query", arg_name="query")
@bp.output(ReportOut(many=True))
@bp.doc(summary="All reports, optionally by status (admin)")
def all_reports(query):
    return service.all_reports(query["status"])


@bp.patch("/<int:report_id>")
@bp.auth_required(token_auth, roles=["admin"])
@bp.input(ReportStatusIn, arg_name="data")
@bp.output(ReportOut)
@bp.doc(summary="Change a report's status and email the passenger (admin)", responses=[404, 422])
def change_status(report_id, data):
    return service.change_status(report_id, data["status"])