"""API tests for favorites, reports (with email) and admin statistics."""


def test_favorites_belong_to_their_owner(client, network, user_headers, other_user_headers):
    created = client.post("/api/favorites", json={"from_stop_id": 1, "to_stop_id": 5}, headers=user_headers)
    assert created.status_code == 201 and created.get_json()["to_stop"]["name_en"] == "Mohakhali"
    assert client.post("/api/favorites", json={"from_stop_id": 1, "to_stop_id": 5}, headers=user_headers).status_code == 409
    assert client.get("/api/favorites", headers=other_user_headers).get_json() == []
    fav_id = created.get_json()["id"]
    assert client.delete(f"/api/favorites/{fav_id}", headers=other_user_headers).status_code == 404
    assert client.delete(f"/api/favorites/{fav_id}", headers=user_headers).status_code == 204


def test_report_review_sends_one_email(client, network, user_headers, admin_headers, capsys):
    report = client.post("/api/reports", json={"type": "overcharging", "message": "Asked Tk 40 for a short ride.", "bus_id": 1},
                         headers=user_headers).get_json()
    assert report["status"] == "open" and report["bus"]["name"] == "Bus A"
    assert client.get("/api/reports", headers=user_headers).status_code == 403
    capsys.readouterr()

    changed = client.patch(f"/api/reports/{report['id']}", json={"status": "reviewed"}, headers=admin_headers)
    assert changed.get_json()["status"] == "reviewed"
    assert "is now reviewed" in capsys.readouterr().out

    client.patch(f"/api/reports/{report['id']}", json={"status": "reviewed"}, headers=admin_headers)
    assert "EMAIL" not in capsys.readouterr().out  # same status: no second email


def test_invalid_report_is_422(client, user_headers):
    response = client.post("/api/reports", json={"type": "spam", "message": "short"}, headers=user_headers)
    assert set(response.get_json()["detail"]["json"]) == {"type", "message"}


def test_stats_for_admin_only(client, network, user_headers, admin_headers):
    for _ in range(2):
        client.get("/api/search", query_string={"from_stop": 1, "to_stop": 5})
    assert client.get("/api/admin/stats", headers=user_headers).status_code == 403
    stats = client.get("/api/admin/stats", headers=admin_headers).get_json()
    assert stats["totals"]["stops"] == 7 and stats["totals"]["searches"] == 2
    assert stats["top_searches"][0] == {"from_stop": "Mirpur 10", "to_stop": "Mohakhali", "count": 2}
    assert len(stats["searches_last_7_days"]) == 7 and stats["searches_last_7_days"][-1]["count"] == 2