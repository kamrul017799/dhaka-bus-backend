"""API tests for the stops and buses admin endpoints (roles and rules)."""

NEW_STOP = {"name_en": "Banani", "latitude": 23.79, "longitude": 90.40}


def test_reading_is_public(client, network):
    assert len(client.get("/api/stops").get_json()) == 7
    assert [rs["stop"]["name_en"] for rs in client.get("/api/buses/1").get_json()["route_stops"]] == [
        "Mirpur 10", "Farmgate", "Shahbag", "Motijheel"]


def test_changes_need_admin(client, network, user_headers):
    assert client.post("/api/stops", json=NEW_STOP).status_code == 401
    assert client.post("/api/stops", json=NEW_STOP, headers=user_headers).status_code == 403


def test_admin_can_add_a_stop_once(client, network, admin_headers):
    assert client.post("/api/stops", json=NEW_STOP, headers=admin_headers).status_code == 201
    assert client.post("/api/stops", json={**NEW_STOP, "name_en": "BANANI"}, headers=admin_headers).status_code == 409


def test_swapped_coordinates_are_rejected(client, admin_headers):
    response = client.post("/api/stops", json={"name_en": "X stop", "latitude": 90.4, "longitude": 23.7}, headers=admin_headers)
    assert response.status_code == 422


def test_stop_used_by_a_bus_cannot_be_deleted(client, network, admin_headers):
    assert client.delete("/api/stops/1", headers=admin_headers).status_code == 409
    assert client.delete("/api/stops/7", headers=admin_headers).status_code == 204  # Lonely Stop: unused


def test_new_bus_stop_list_is_used_by_the_search(client, network, admin_headers):
    # Before: Lonely Stop has no bus. After adding one, the search must find it (graph rebuilt).
    assert client.get("/api/search", query_string={"from_stop": 1, "to_stop": 7}).get_json()["count"] == 0
    bus_id = client.post("/api/buses", json={"name": "Bus D", "route_label": "Mirpur - Lonely"}, headers=admin_headers).get_json()["id"]
    client.put(f"/api/buses/{bus_id}/stops", json={"stop_ids": [1, 7]}, headers=admin_headers)
    assert client.get("/api/search", query_string={"from_stop": 1, "to_stop": 7}).get_json()["count"] == 1