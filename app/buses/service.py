"""
app/buses/service.py - the rules for buses and their stop order.

PURPOSE
    Create, change and delete buses, and replace a bus's ordered stop list.
    When the stop list changes, the distance between each pair of
    neighbouring stops is recalculated (Haversine).

HOW IT CONNECTS
    Called by app/buses/routes.py. Writes buses and route_stops; reads stops.
    Uses haversine_km() from app/search/geo.py. The route search (Day 4)
    reads the route_stops rows written here; every change calls
    invalidate_network() so the search graph is rebuilt.
"""
from apiflask import abort
from sqlalchemy import select

from app.extensions import db
from app.models import Bus, RouteStop, Stop
from app.search.geo import haversine_km
from app.search.service import invalidate_network


def list_buses() -> list[Bus]:
    return list(db.session.scalars(select(Bus).order_by(Bus.name, Bus.route_label)))


def get_bus_or_404(bus_id: int) -> Bus:
    bus = db.session.get(Bus, bus_id)
    if bus is None:
        abort(404, f"Bus {bus_id} not found.")
    return bus


def create_bus(data: dict) -> Bus:
    bus = Bus(**data)
    db.session.add(bus)
    db.session.commit()
    invalidate_network()
    return bus


def update_bus(bus: Bus, data: dict) -> Bus:
    for key, value in data.items():
        setattr(bus, key, value)
    db.session.commit()
    invalidate_network()
    return bus


def delete_bus(bus: Bus) -> None:
    db.session.delete(bus)  # its route_stops are deleted too (cascade)
    db.session.commit()
    invalidate_network()


def set_bus_stops(bus: Bus, stop_ids: list[int]) -> Bus:
    """Replace the bus's whole stop list (ids in travel order) and recalculate distances.

    Checks: no stop twice in a row, every id exists. Old rows are removed first
    so the (bus, sequence) unique rule is never broken.
    """
    for prev, nxt in zip(stop_ids, stop_ids[1:]):
        if prev == nxt:
            abort(422, f"Stop {prev} appears twice in a row.")

    stops = {s.id: s for s in db.session.scalars(select(Stop).where(Stop.id.in_(stop_ids)))}
    missing = sorted(set(stop_ids) - set(stops))
    if missing:
        abort(404, f"Stop id(s) not found: {missing}")

    bus.route_stops.clear()
    db.session.flush()
    for seq, stop_id in enumerate(stop_ids, start=1):
        distance = None
        if seq < len(stop_ids):
            a, b = stops[stop_id], stops[stop_ids[seq]]
            distance = round(haversine_km(a.latitude, a.longitude, b.latitude, b.longitude), 3)
        bus.route_stops.append(RouteStop(stop_id=stop_id, sequence=seq, distance_to_next_km=distance))
    db.session.commit()
    invalidate_network()
    return bus