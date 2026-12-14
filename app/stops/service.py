"""
app/stops/service.py - the rules for stops.

PURPOSE
    - no two stops with the same name (case-insensitive) -> 409
    - a stop that a bus still uses cannot be deleted     -> 409 with a clear message
    - updates change only the fields that were sent

HOW IT CONNECTS
    Called by app/stops/routes.py. Reads and writes the stops table; reads
    route_stops to check whether a stop is in use.
"""
import difflib

from apiflask import abort
from sqlalchemy import func, or_, select

from app.extensions import db
from app.models import RouteStop, Stop


def list_stops(q: str | None, limit: int) -> list[Stop]:
    query = select(Stop).order_by(Stop.name_en).limit(limit)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.where(or_(Stop.name_en.ilike(pattern), Stop.name_bn.ilike(pattern)))
    return list(db.session.scalars(query))


def autocomplete(q: str, limit: int = 8) -> list[Stop]:
    """Stop suggestions while typing (FR-02).

    Order: names that START with the text, then names that CONTAIN it,
    then close spellings (difflib), so "farmget" still finds Farmgate.
    Works for English and Bangla names.
    """
    text = q.strip().lower()
    stops = list(db.session.scalars(select(Stop).order_by(Stop.name_en)))
    starts = [s for s in stops if s.name_en.lower().startswith(text) or (s.name_bn or "").startswith(q.strip())]
    contains = [s for s in stops if s not in starts and (text in s.name_en.lower() or q.strip() in (s.name_bn or ""))]
    results = starts + contains
    if len(results) < limit:
        by_name = {s.name_en.lower(): s for s in stops if s not in results}
        results += [by_name[name] for name in difflib.get_close_matches(text, list(by_name), n=limit, cutoff=0.6)]
    return results[:limit]

def get_stop_or_404(stop_id: int) -> Stop:
    stop = db.session.get(Stop, stop_id)
    if stop is None:
        abort(404, f"Stop {stop_id} not found.")
    return stop


def _ensure_name_free(name: str, ignore_id: int | None = None) -> None:
    """Abort with 409 if another stop already has this name (ignoring upper/lower case)."""
    existing = db.session.scalar(select(Stop).where(func.lower(Stop.name_en) == name.strip().lower()))
    if existing and existing.id != ignore_id:
        abort(409, f"A stop named '{existing.name_en}' already exists.")


def create_stop(data: dict) -> Stop:
    _ensure_name_free(data["name_en"])
    stop = Stop(**data)
    db.session.add(stop)
    db.session.commit()
    return stop


def update_stop(stop: Stop, data: dict) -> Stop:
    """Partial update: `data` holds only the fields the admin sent."""
    if "name_en" in data:
        _ensure_name_free(data["name_en"], ignore_id=stop.id)
    for key, value in data.items():
        setattr(stop, key, value)
    db.session.commit()
    return stop


def delete_stop(stop: Stop) -> None:
    """Refuse to delete a stop that is part of any bus route, and say why."""
    used = db.session.scalar(select(func.count()).select_from(RouteStop).where(RouteStop.stop_id == stop.id))
    if used:
        abort(409, f"'{stop.name_en}' is used by {used} bus route stop(s). Remove it from those buses first.")
    db.session.delete(stop)
    db.session.commit()