"""
app/cli.py - the "flask seed" command: loads the route data into the database.

PURPOSE
    Reads data/stops.csv and data/routes.json, checks them for mistakes,
    measures the distance between neighbouring stops and saves everything
    into the stops, buses and route_stops tables.

        flask seed           straight-line distances (fast, works offline)
        flask seed --osrm    real road distances from OSRM (slower, needs internet)

    Safe to run again: stops are updated by name, and each bus's stop list is rebuilt.

HOW IT CONNECTS
    - create_app() registers this command (app.cli.add_command).
    - Writes rows with db.session and the Stop, Bus, RouteStop models (app/models.py).
    - Uses haversine_km() from app/search/geo.py.
    - The route search (Day 4) reads the route_stops rows this command creates.
"""
import csv
import json
import time
import urllib.request
from pathlib import Path

import click
from flask.cli import with_appcontext
from sqlalchemy import select

from app.extensions import db
from app.models import Bus, RouteStop, Stop, User
from app.search.geo import haversine_km

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LAT_RANGE = (23.6, 24.0)  # Dhaka area: rejects wrong or swapped coordinates
LNG_RANGE = (90.2, 90.6)


def load_stops(path: Path) -> tuple[dict, list[str]]:
    """Read stops.csv. Returns ({name_en: stop data}, [problems found]).

    Checks: empty names, duplicate names, missing numbers, coordinates outside Dhaka.
    """
    stops, errors = {}, []
    with path.open(encoding="utf-8-sig", newline="") as f:  # utf-8-sig also reads files saved by Excel
        for line_no, row in enumerate(csv.DictReader(f), start=2):
            name = (row.get("name_en") or "").strip()
            if not name:
                errors.append(f"stops.csv line {line_no}: name_en is empty")
                continue
            if name in stops:
                errors.append(f"stops.csv line {line_no}: '{name}' is listed twice")
                continue
            try:
                lat, lng = float(row["latitude"]), float(row["longitude"])
            except (KeyError, TypeError, ValueError):
                errors.append(f"stops.csv line {line_no}: '{name}' has a missing or invalid latitude/longitude")
                continue
            if not (LAT_RANGE[0] <= lat <= LAT_RANGE[1] and LNG_RANGE[0] <= lng <= LNG_RANGE[1]):
                errors.append(f"stops.csv line {line_no}: '{name}' ({lat}, {lng}) is outside Dhaka - swapped?")
                continue
            stops[name] = {
                "name_en": name,
                "name_bn": (row.get("name_bn") or "").strip() or None,
                "latitude": lat,
                "longitude": lng,
                "area": (row.get("area") or "").strip() or None,
            }
    return stops, errors


def load_routes(path: Path, stop_names: set[str]) -> tuple[list, list[str]]:
    """Read routes.json. Returns ([buses], [problems found]).

    Checks: required fields, at least 2 stops, every stop name exists in stops.csv.
    """
    errors = []
    with path.open(encoding="utf-8") as f:
        routes = json.load(f)
    for i, route in enumerate(routes, start=1):
        label = f"routes.json bus #{i} ({route.get('name', 'no name')})"
        for key in ("name", "route_label", "stops"):
            if key not in route:
                errors.append(f"{label}: missing '{key}'")
        if len(route.get("stops", [])) < 2:
            errors.append(f"{label}: needs at least 2 stops")
        for name in route.get("stops", []):
            if name not in stop_names:
                errors.append(f"{label}: stop '{name}' is not in stops.csv (check the spelling)")
    return routes, errors


def road_distance_km(a: dict, b: dict) -> float:
    """Road distance from the free OSRM routing service. Note: OSRM wants longitude first."""
    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{a['longitude']},{a['latitude']};{b['longitude']},{b['latitude']}?overview=false"
    )
    request = urllib.request.Request(url, headers={"User-Agent": "dhaka-bus-route-finder (student project)"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)["routes"][0]["distance"] / 1000


def distance_km(a: dict, b: dict, use_osrm: bool) -> float:
    """Road distance if --osrm is on and OSRM answers; otherwise straight-line distance."""
    if use_osrm:
        try:
            km = road_distance_km(a, b)
            time.sleep(1)  # be polite to the free service
            return km
        except Exception as exc:
            click.echo(f"  ! OSRM failed for {a['name_en']} -> {b['name_en']} ({exc}); using straight-line distance")
    return haversine_km(a["latitude"], a["longitude"], b["latitude"], b["longitude"])


def save_to_database(stops: dict, routes: list, use_osrm: bool) -> None:
    """Insert or update stops, then rebuild each bus's ordered stop list.

    Runs as ONE transaction: if anything fails, nothing is saved (rollback).
    """
    try:
        stop_ids = {}
        for data in stops.values():
            stop = db.session.scalar(select(Stop).where(Stop.name_en == data["name_en"]))
            if stop is None:
                stop = Stop(**data)
                db.session.add(stop)
            else:
                for key, value in data.items():
                    setattr(stop, key, value)
            db.session.flush()  # gives a new stop its id now
            stop_ids[data["name_en"]] = stop.id
        click.echo(f"  [OK] {len(stop_ids)} stops saved")

        measured = {}  # each pair of stops is measured only once
        for route in routes:
            bus = db.session.scalar(
                select(Bus).where(Bus.name == route["name"], Bus.route_label == route["route_label"])
            )
            if bus is None:
                bus = Bus(name=route["name"], route_label=route["route_label"])
                db.session.add(bus)
            bus.is_bidirectional = route.get("is_bidirectional", True)
            bus.transport_type = route.get("transport_type", "bus")
            bus.route_stops.clear()
            db.session.flush()  # removes the old stop list before the new one is added

            names, total = route["stops"], 0.0
            for seq, name in enumerate(names, start=1):
                dist = None
                if seq < len(names):  # the last stop has no next stop
                    pair = (name, names[seq])
                    if pair not in measured:
                        measured[pair] = round(distance_km(stops[name], stops[names[seq]], use_osrm), 3)
                    dist = measured[pair]
                    total += dist
                bus.route_stops.append(RouteStop(stop_id=stop_ids[name], sequence=seq, distance_to_next_km=dist))
            click.echo(f"  [OK] {route['name']} ({route['route_label']}): {len(names)} stops, {total:.1f} km")




        db.session.commit()
        from app.search.service import invalidate_network

        invalidate_network()  # the search graph must use the new data
    except Exception:
        db.session.rollback()
        raise


@click.command("seed")
@click.option("--osrm", is_flag=True, help="Use real road distances from OSRM (needs internet).")
@with_appcontext
def seed_command(osrm: bool) -> None:
    """Load data/stops.csv and data/routes.json into the database."""
    try:
        stops, errors = load_stops(DATA_DIR / "stops.csv")
        routes, route_errors = load_routes(DATA_DIR / "routes.json", set(stops))
    except FileNotFoundError as exc:
        raise click.ClickException(f"File not found: {exc.filename}")
    except json.JSONDecodeError as exc:
        raise click.ClickException(f"routes.json is not valid JSON: line {exc.lineno}, column {exc.colno}: {exc.msg}")

    errors += route_errors
    if errors:  # check everything first; save nothing if the data has mistakes
        click.echo("Problems found in the data files. Nothing was saved:")
        for error in errors:
            click.echo(f"  - {error}")
        raise SystemExit(1)

    used = {name for route in routes for name in route["stops"]}
    for name in sorted(set(stops) - used):
        click.echo(f"  ! Note: stop '{name}' is not used by any bus")

    click.echo(f"Data files OK: {len(stops)} stops, {len(routes)} buses")
    click.echo("Distances: " + ("OSRM road distances" if osrm else "straight-line (Haversine)"))
    save_to_database(stops, routes, osrm)
    click.echo("Done. Data is in the database.")



MAP_TEMPLATE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Route data check</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body,#map{height:100%;margin:0;font-family:sans-serif}
#legend{position:absolute;top:10px;right:10px;z-index:1000;background:#fff;padding:8px 12px;border-radius:6px;box-shadow:0 1px 4px #0004;font-size:13px}</style>
</head><body><div id="map"></div><div id="legend"></div>
<script>
const data = __DATA__;
const colors = ["#e6194b","#3cb44b","#4363d8","#f58231","#911eb4","#42d4f4","#f032e6","#9a6324","#800000","#469990","#000075","#808000","#bfef45","#fabed4","#aaffc3"];
const map = L.map("map");
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {attribution: "&copy; OpenStreetMap contributors"}).addTo(map);
const all = [];
let legend = "<b>Buses</b><br>";
data.buses.forEach((bus, i) => {
  const color = colors[i % colors.length];
  const points = bus.stops.map(s => [s.lat, s.lng]);
  L.polyline(points, {color, weight: 5, opacity: 0.7}).addTo(map).bindPopup(bus.name + "<br>" + bus.route_label);
  legend += `<span style="color:${color}">&#9632;</span> ${bus.name}<br>`;
  all.push(...points);
});
data.stops.forEach(s => {
  L.circleMarker([s.lat, s.lng], {radius: 6, color: "#222", fillColor: "#fff", fillOpacity: 1, weight: 2})
    .addTo(map).bindTooltip(s.name + (s.used ? "" : " (not used by any bus)"));
});
document.getElementById("legend").innerHTML = legend;
map.fitBounds(all.length ? all : data.stops.map(s => [s.lat, s.lng]), {padding: [30, 30]});
</script></body></html>"""


@click.command("map")
def map_command() -> None:
    """Draw data/stops.csv and data/routes.json on a map: writes data/routes_map.html.

    WHY: wrong coordinates or a wrong stop order are easy to see on a map
    (a line jumping across the city). Open the file in a browser to check
    every bus before the demo (checkpoint CP1). Reads only the data files,
    so it works even before "flask seed".
    """
    stops, errors = load_stops(DATA_DIR / "stops.csv")
    routes, route_errors = load_routes(DATA_DIR / "routes.json", set(stops))
    if errors or route_errors:
        click.echo("Fix these problems first:")
        for error in errors + route_errors:
            click.echo(f"  - {error}")
        raise SystemExit(1)

    used = {name for route in routes for name in route["stops"]}
    data = {
        "stops": [{"name": s["name_en"], "lat": s["latitude"], "lng": s["longitude"], "used": s["name_en"] in used} for s in stops.values()],
        "buses": [
            {
                "name": r["name"],
                "route_label": r["route_label"],
                "stops": [{"lat": stops[n]["latitude"], "lng": stops[n]["longitude"]} for n in r["stops"]],
            }
            for r in routes
        ],
    }
    out = DATA_DIR / "routes_map.html"
    out.write_text(MAP_TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False)), encoding="utf-8")
    click.echo(f"Map written to {out}  - open it in your browser.")


@click.command("create-admin")
@click.argument("email")
@click.option("--name", default="Admin", help="Display name for a new admin.")
@click.password_option(help="Asked twice, hidden while typing.")
@with_appcontext
def create_admin_command(email: str, name: str, password: str) -> None:
    """Create an admin account, or make an existing user an admin with a new password.

    WHY: admins are never created through the public register endpoint; only
    someone with access to the server can make one.
        flask create-admin admin@dhakabus.com
    """
    from app.auth.service import get_user_by_email, hash_password

    if len(password) < 8:
        raise click.ClickException("Password must be at least 8 characters.")
    user = get_user_by_email(email)
    if user is None:
        db.session.add(User(name=name, email=email.strip().lower(), password_hash=hash_password(password), role="admin"))
        click.echo(f"Admin created: {email}")
    else:
        user.role, user.password_hash = "admin", hash_password(password)
        click.echo(f"Existing user is now an admin, password updated: {email}")
    db.session.commit()




@click.command("try-search")
@click.argument("from_name")
@click.argument("to_name")
@with_appcontext
def try_search_command(from_name: str, to_name: str) -> None:
    """Try the route search from the terminal:  flask try-search "Mirpur 10" "Mohakhali"

    WHY: lets us check the algorithm (Day 4) before the search API exists (Day 5).
    Shows each search separately, then the final ranked results.
    """
    from app.search.graph import find_direct, find_fewest_transfers, find_routes, find_shortest_distance
    from app.search.service import get_network

    names = {s.id: s.name_en for s in db.session.scalars(select(Stop))}
    ids = {name.lower(): stop_id for stop_id, name in names.items()}
    start, end = ids.get(from_name.lower()), ids.get(to_name.lower())
    if start is None or end is None:
        raise click.ClickException("Unknown stop name. Check the spelling (see data/stops.csv).")

    def describe(journey) -> str:
        parts = [
            f"{r.line.bus_name}: {names[r.from_stop]} -> {names[r.to_stop]} ({r.distance_km:.1f} km)"
            for r in journey.rides
        ]
        return " | change | ".join(parts) + f"   = {journey.distance_km:.1f} km, {journey.transfers} change(s)"

    net = get_network()
    click.echo(f"\nNetwork: {len(net.lines)} lines (each two-way bus counted once per direction)\n")
    click.echo("1) Direct buses:")
    for journey in find_direct(net, start, end):
        click.echo("    " + describe(journey))
    click.echo("2) BFS - fewest buses:")
    for journey in find_fewest_transfers(net, start, end):
        click.echo("    " + describe(journey))
    click.echo("3) Dijkstra - shortest distance:")
    shortest = find_shortest_distance(net, start, end)
    click.echo("    " + (describe(shortest) if shortest else "none"))
    click.echo("\nFINAL RESULTS (what the app will show):")
    results = find_routes(net, start, end)
    for n, journey in enumerate(results, start=1):
        click.echo(f"  {n}. {describe(journey)}")
    if not results:
        click.echo("  No route found.")