"""API tests for GET /api/search and autocomplete (checkpoint CP2: results in under 2 seconds)."""
import time

from app.models import SearchLog


def search(client, a, b):
    return client.get("/api/search", query_string={"from_stop": a, "to_stop": b})


def test_direct_route_with_fare_and_stops(client, network):
    route = search(client, 1, 4).get_json()["routes"][0]
    assert route["transfers"] == 0
    assert route["total_distance_km"] == 6.0
    assert route["total_fare"] == 16  # 6 km x 2.70 = 16.2 -> 16
    assert [s["name_en"] for s in route["rides"][0]["stops"]] == ["Mirpur 10", "Farmgate", "Shahbag", "Motijheel"]


def test_route_with_one_change(client, network):
    body = search(client, 1, 5).get_json()
    assert body["routes"][0]["transfer_stops"] == ["Farmgate"]
    assert body["routes"][0]["total_fare"] == 20  # two rides, Tk 10 minimum each
    assert "change at Farmgate" in body["message"]


def test_one_way_bus_is_not_offered_backwards(client, network):
    assert search(client, 3, 6).get_json()["count"] == 0


def test_bad_requests(client, network):
    assert search(client, 1, 1).status_code == 400
    assert search(client, 1, 999).status_code == 404
    assert client.get("/api/search", query_string={"from_stop": 1}).status_code == 422


def test_no_route_is_not_an_error(client, network):
    body = search(client, 1, 7).get_json()
    assert body["routes"] == [] and "No bus route found" in body["message"]


def test_every_search_is_logged(client, network):
    search(client, 1, 4)
    search(client, 1, 5)
    assert SearchLog.query.count() == 2


def test_search_is_fast(client, network):
    started = time.perf_counter()
    assert search(client, 1, 5).status_code == 200
    assert time.perf_counter() - started < 2.0  # CP2


def test_autocomplete(client, network):
    names = lambda q: [s["name_en"] for s in client.get("/api/stops/search", query_string={"q": q}).get_json()]
    assert names("mir")[0] == "Mirpur 10"
    assert "Farmgate" in names("farmget")  # typo
    assert names("শাহ") == ["Shahbag"]  # Bangla
    assert client.get("/api/stops/search", query_string={"q": "m"}).status_code == 422