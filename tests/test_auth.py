"""API tests for accounts, login, roles and password reset (app/auth/)."""
import re


def test_register_login_and_me(client):
    assert client.post("/api/auth/register", json={"name": "Rahim", "email": "Rahim@Test.com", "password": "secret123"}).status_code == 201
    token = client.post("/api/auth/login", json={"email": "rahim@test.com", "password": "secret123"}).get_json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).get_json()
    assert me["email"] == "rahim@test.com" and me["role"] == "passenger"
    assert "password_hash" not in me


def test_duplicate_email_is_409(client, user_headers):
    response = client.post("/api/auth/register", json={"name": "Rahim", "email": "rahim@test.com", "password": "secret123"})
    assert response.status_code == 409


def test_invalid_input_is_422_with_field_errors(client):
    body = client.post("/api/auth/register", json={"name": "R", "email": "nope", "password": "1"}).get_json()
    assert set(body["detail"]["json"]) == {"name", "email", "password"}
    assert body["error"] == "Unprocessable Content"


def test_wrong_password_is_401(client, user_headers):
    assert client.post("/api/auth/login", json={"email": "rahim@test.com", "password": "wrongpass"}).status_code == 401


def test_missing_or_fake_token_is_401(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer fake"}).status_code == 401


def test_password_reset_works_once(client, user_headers, capsys):
    client.post("/api/auth/forgot-password", json={"email": "rahim@test.com"})
    token = re.search(r"token=(\S+)", capsys.readouterr().out).group(1)  # the email is printed in tests

    ok = client.post("/api/auth/reset-password", json={"token": token, "new_password": "newpass123"})
    assert ok.status_code == 200
    assert client.post("/api/auth/login", json={"email": "rahim@test.com", "password": "newpass123"}).status_code == 200
    again = client.post("/api/auth/reset-password", json={"token": token, "new_password": "other1234"})
    assert again.status_code == 400  # single use


def test_forgot_password_does_not_reveal_unknown_emails(client, capsys):
    body = client.post("/api/auth/forgot-password", json={"email": "nobody@test.com"}).get_json()
    assert "If this email is registered" in body["message"]
    assert "EMAIL" not in capsys.readouterr().out