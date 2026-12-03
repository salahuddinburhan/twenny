from fastapi.testclient import TestClient

from api.main import app
from api.tests.conftest import register


def test_change_username(client):
    original_id = register(client).json()["in_game_id"]
    r = client.patch("/api/me/username", json={"username": "Alice_TV"})
    assert r.status_code == 200
    assert r.json()["username"] == "Alice_TV"
    assert r.json()["in_game_id"] == original_id  # the in-game ID never changes
    assert client.get("/api/me").json()["username"] == "Alice_TV"


def test_change_username_to_own_name_in_other_case(client):
    register(client)
    assert client.patch("/api/me/username", json={"username": "ALICE"}).status_code == 200


def test_change_username_taken(client):
    register(client)
    with TestClient(app) as other:
        register(other, email="bob@example.com", username="bob")
    r = client.patch("/api/me/username", json={"username": "BOB"})
    assert r.status_code == 409


def test_change_username_validation_and_auth(client):
    assert client.patch("/api/me/username", json={"username": "newname"}).status_code == 401
    register(client)
    assert client.patch("/api/me/username", json={"username": "no spaces"}).status_code == 422


def test_change_password(client):
    register(client)
    wrong = client.post("/api/me/password", json={"current_password": "nope12345", "new_password": "brandnew123"})
    assert wrong.status_code == 400

    with TestClient(app) as other_device:
        other_device.post("/api/auth/login", json={"email": "alice@example.com", "password": "password123"})
        assert other_device.get("/api/me").status_code == 200

        r = client.post("/api/me/password", json={"current_password": "password123", "new_password": "brandnew123"})
        assert r.status_code == 200
        assert client.get("/api/me").status_code == 200  # this session stays logged in
        assert other_device.get("/api/me").status_code == 401  # other sessions are signed out

    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "password123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "brandnew123"}).status_code == 200


def test_change_password_validates_new_password(client):
    register(client)
    r = client.post("/api/me/password", json={"current_password": "password123", "new_password": "short"})
    assert r.status_code == 422
