"""
app/search/service.py - runs a search, and keeps the bus network in memory.

PURPOSE
    - search_routes(): the full search behind GET /api/search. Checks the two
      stops, runs the algorithm, adds fares and logs the search.
    - get_network(): reading every bus from PostgreSQL on every search would be
      slow, so the graph is built ONCE (on the first search) and kept in memory.
    - invalidate_network(): throws that copy away after data changes, so the
      next search rebuilds it and results are never out of date.

HOW IT CONNECTS
    - Reads buses, route_stops and stops (app/models.py); writes search_logs
      (counted by the admin dashboard, FR-12).
    - Uses app/search/graph.py (algorithm) and app/search/fare.py (fares).
    - app/buses/service.py and "flask seed" call invalidate_network().
    - Called by app/search/routes.py and "flask try-search".
"""
from apiflask import abort
from flask import current_app
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Bus, SearchLog, Stop
from app.search.fare import journey_fare, ride_fare
from app.search.graph import Network, find_routes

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


def search_routes(from_stop_id: int, to_stop_id: int) -> dict:
    """Find up to 5 routes between two stops, with fares, ready for SearchOut.

    Same stop twice -> 400. Unknown stop -> 404. No route -> 200 with an
    empty list and a friendly message (not an error: the stops are valid).
    """
    if from_stop_id == to_stop_id:
        abort(400, "Choose two different stops.")
    stops = {stop.id: stop for stop in db.session.scalars(select(Stop))}
    for stop_id in (from_stop_id, to_stop_id):
        if stop_id not in stops:
            abort(404, f"Stop {stop_id} not found.")

    journeys = find_routes(get_network(), from_stop_id, to_stop_id)

    db.session.add(SearchLog(from_stop_id=from_stop_id, to_stop_id=to_stop_id))
    db.session.commit()

    rate, minimum = current_app.config["FARE_PER_KM"], current_app.config["MIN_FARE"]
    routes = []
    for rank, journey in enumerate(journeys, start=1):
        routes.append(
            {
                "rank": rank,
                "transfers": journey.transfers,
                "transfer_stops": [stops[ride.to_stop].name_en for ride in journey.rides[:-1]],
                "total_distance_km": round(journey.distance_km, 1),
                "total_fare": journey_fare(journey, rate, minimum),
                "rides": [
                    {
                        "bus_id": ride.line.bus_id,
                        "bus_name": ride.line.bus_name,
                        "route_label": ride.line.route_label,
                        "from_stop": stops[ride.from_stop].name_en,
                        "to_stop": stops[ride.to_stop].name_en,
                        "distance_km": round(ride.distance_km, 1),
                        "fare": ride_fare(ride.distance_km, rate, minimum),
                        "stops": [stops[stop_id] for stop_id in ride.stop_ids],
                    }
                    for ride in journey.rides
                ],
            }
        )

    if not routes:
        message = "No bus route found between these stops yet."
    elif routes[0]["transfers"] == 0:
        message = f"{len(routes)} route(s) found. Direct bus available."
    else:
        message = f"{len(routes)} route(s) found. No direct bus: change at {', '.join(routes[0]['transfer_stops'])}."

    return {
        "from_stop": stops[from_stop_id],
        "to_stop": stops[to_stop_id],
        "count": len(routes),
        "message": message,
        "routes": routes,
    }