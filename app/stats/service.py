"""
app/stats/service.py - counts for the admin dashboard.

PURPOSE
    - totals: stops, buses, users, searches, open reports
    - top 5 searched trips (From -> To)
    - searches per day for the last 7 days (days with 0 searches included,
      so the chart has no gaps)

HOW IT CONNECTS
    Reads stops, buses, users, reports and search_logs with COUNT / GROUP BY
    queries - the database does the counting, not Python.
"""
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from app.extensions import db
from app.models import Bus, Report, SearchLog, Stop, User


def _count(query) -> int:
    return db.session.scalar(query) or 0


def get_stats() -> dict:
    totals = {
        "stops": _count(select(func.count()).select_from(Stop)),
        "buses": _count(select(func.count()).select_from(Bus)),
        "active_buses": _count(select(func.count()).select_from(Bus).where(Bus.is_active.is_(True))),
        "users": _count(select(func.count()).select_from(User)),
        "searches": _count(select(func.count()).select_from(SearchLog)),
        "open_reports": _count(select(func.count()).select_from(Report).where(Report.status == "open")),
    }

    # Top 5 trips: group the logs by (from, to), count, and join the stop names.
    from_stop, to_stop = aliased(Stop), aliased(Stop)
    top_rows = db.session.execute(
        select(from_stop.name_en, to_stop.name_en, func.count().label("n"))
        .select_from(SearchLog)
        .join(from_stop, SearchLog.from_stop_id == from_stop.id)
        .join(to_stop, SearchLog.to_stop_id == to_stop.id)
        .group_by(from_stop.name_en, to_stop.name_en)
        .order_by(func.count().desc())
        .limit(5)
    ).all()
    top_searches = [{"from_stop": a, "to_stop": b, "count": n} for a, b, n in top_rows]

    # Searches per day, last 7 days (today included), in UTC.
    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=6)
    since = datetime.combine(first_day, time.min, tzinfo=timezone.utc)
    day = func.date(SearchLog.searched_at)
    rows = db.session.execute(select(day, func.count()).where(SearchLog.searched_at >= since).group_by(day)).all()
    per_day = {str(d): n for d, n in rows}
    days = [first_day + timedelta(days=i) for i in range(7)]
    searches_last_7_days = [{"date": d.isoformat(), "count": per_day.get(d.isoformat(), 0)} for d in days]

    return {"totals": totals, "top_searches": top_searches, "searches_last_7_days": searches_last_7_days}