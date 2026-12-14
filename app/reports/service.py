"""
app/reports/service.py - the rules for reports.

PURPOSE
    - any logged-in passenger can send a report (optionally about one bus)
    - a passenger sees only their own reports; admins see all, filterable by status
    - when an admin changes the status, the passenger gets an email (FR-14)

HOW IT CONNECTS
    Called by app/reports/routes.py. Reads/writes the reports table.
    Sends the email with send_email() (app/email.py) and the
    templates/email/report_status.txt/.html templates.
"""
from apiflask import abort
from sqlalchemy import select

from app.email import send_email
from app.extensions import db
from app.models import Bus, Report, User


def create_report(user: User, data: dict) -> Report:
    if data.get("bus_id") is not None and db.session.get(Bus, data["bus_id"]) is None:
        abort(404, f"Bus {data['bus_id']} not found.")
    report = Report(user_id=user.id, type=data["type"], message=data["message"].strip(), bus_id=data.get("bus_id"))
    db.session.add(report)
    db.session.commit()
    return report


def my_reports(user: User) -> list[Report]:
    return list(db.session.scalars(select(Report).where(Report.user_id == user.id).order_by(Report.created_at.desc())))


def all_reports(status: str | None) -> list[Report]:
    query = select(Report).order_by(Report.created_at.desc())
    if status:
        query = query.where(Report.status == status)
    return list(db.session.scalars(query))


def change_status(report_id: int, status: str) -> Report:
    """Save the new status and email the passenger - only if the status really changed."""
    report = db.session.get(Report, report_id)
    if report is None:
        abort(404, f"Report {report_id} not found.")
    if report.status != status:
        report.status = status
        db.session.commit()
        send_email(report.user.email, f"Your report #{report.id} is now {status}", "report_status", report=report)
    return report