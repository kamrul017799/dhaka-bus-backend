"""
tests/conftest.py - shared setup ("fixtures") for every test.

PURPOSE
    Every test gets a FRESH app with an EMPTY in-memory SQLite database
    (TestConfig), so tests never touch PostgreSQL and never affect each other.
    Fixtures here create: the app, a test client, a tiny bus network, an admin,
    a passenger, and their login headers.

HOW IT CONNECTS
    create_app(TestConfig) from app/__init__.py and config.py. pytest finds
    this file automatically and passes fixtures to any test that names them
    as a parameter, e.g.  def test_x(client, network): ...

THE TEST NETWORK (km between neighbours = 2.0)
    Bus A (both ways): Mirpur 10 - Farmgate - Shahbag - Motijheel
    Bus B (both ways): Mohakhali - Farmgate - Shahbag
    Bus C (ONE way):   Science Lab -> Shahbag
    Lonely Stop: no bus at all
"""
import pytest

from app import create_app
from app.auth.service import hash_password
from app.extensions import db
from app.models import Bus, RouteStop, Stop, User
from config import TestConfig

STOPS = {
    1: ("Mirpur 10", "মিরপুর ১০", 23.80, 90.36),
    2: ("Farmgate", "ফার্মগেট", 23.79, 90.37),
    3: ("Shahbag", "শাহবাগ", 23.78, 90.38),
    4: ("Motijheel", "মতিঝিল", 23.77, 90.39),
    5: ("Mohakhali", "মহাখালী", 23.81, 90.40),
    6: ("Science Lab", None, 23.76, 90.41),
    7: ("Lonely Stop", None, 23.70, 90.45),
}
BUSES = [(1, "Bus A", [1, 2, 3, 4], True), (2, "Bus B", [5, 2, 3], True), (3, "Bus C", [6, 3], False)]


@pytest.fixture
def app():
    """A new app + empty database for each test; everything is deleted afterwards."""
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Sends fake HTTP requests to the app, no server needed: client.get("/api/health")."""
    return app.test_client()


@pytest.fixture
def network(app):
    """Load the small test network above into the test database."""
    for sid, (name, name_bn, lat, lng) in STOPS.items():
        db.session.add(Stop(id=sid, name_en=name, name_bn=name_bn, latitude=lat, longitude=lng))
    for bid, name, stop_ids, both_ways in BUSES:
        db.session.add(Bus(id=bid, name=name, route_label=f"{name} route", is_bidirectional=both_ways))
        for seq, sid in enumerate(stop_ids, start=1):
            km = 2.0 if seq < len(stop_ids) else None
            db.session.add(RouteStop(bus_id=bid, stop_id=sid, sequence=seq, distance_to_next_km=km))
    db.session.commit()


def _login_headers(client, email: str, password: str) -> dict:
    token = client.post("/api/auth/login", json={"email": email, "password": password}).get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client):
    db.session.add(User(name="Admin", email="admin@test.com", password_hash=hash_password("adminpass123"), role="admin"))
    db.session.commit()
    return _login_headers(client, "admin@test.com", "adminpass123")


@pytest.fixture
def user_headers(client):
    client.post("/api/auth/register", json={"name": "Rahim", "email": "rahim@test.com", "password": "secret123"})
    return _login_headers(client, "rahim@test.com", "secret123")


@pytest.fixture
def other_user_headers(client):
    client.post("/api/auth/register", json={"name": "Karim", "email": "karim@test.com", "password": "secret123"})
    return _login_headers(client, "karim@test.com", "secret123")