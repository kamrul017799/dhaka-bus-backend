"""
app/search/service.py - builds the bus network from the database and keeps it in memory.

PURPOSE
    Reading every bus and stop from PostgreSQL on every search would be slow.
    So the network (graph) is built ONCE, on the first search, and kept in
    memory. When an admin changes buses or stops, the copy is thrown away and
    rebuilt on the next search, so results are never out of date.

HOW IT CONNECTS
    - Reads the buses and route_stops tables (app/models.py).
    - Builds a Network from app/search/graph.py.
    - app/buses/service.py, app/stops/service.py and "flask seed" call
      invalidate_network() after they change data.
    - The search API (Day 5) and "flask try-search" call get_network().
"""
from flask import current_app
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Bus
from app.search.graph import Network

_CACHE_KEY = "bus_network"


def load_network() -> Network:
    """Read every ACTIVE bus with its ordered stops and build the graph."""
    buses = db.session.scalars(select(Bus).where(Bus.is_active.is_(True)).options(selectinload(Bus.route_stops))).all()
    return Network.from_buses(
        [
            {
                "id": bus.id,
                "name": bus.name,
                "route_label": bus.route_label,
                "is_bidirectional": bus.is_bidirectional,
                "stops": [(rs.stop_id, rs.distance_to_next_km) for rs in bus.route_stops],
            }
            for bus in buses
        ]
    )


def get_network() -> Network:
    """Return the network kept in memory, building it first if needed."""
    network = current_app.extensions.get(_CACHE_KEY)
    if network is None:
        network = load_network()
        current_app.extensions[_CACHE_KEY] = network
    return network


def invalidate_network() -> None:
    """Forget the copy in memory; the next search rebuilds it from the database."""
    current_app.extensions.pop(_CACHE_KEY, None)