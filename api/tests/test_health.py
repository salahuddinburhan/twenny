import api.main


def test_health_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "up"}


def test_health_reports_db_down(client, monkeypatch):
    monkeypatch.setattr(api.main, "ping", lambda: False)
    r = client.get("/api/health")
    assert r.status_code == 503
    assert r.json()["database"] == "down"


def test_uses_test_database():
    from api.config import get_settings

    url = get_settings().db_url
    assert url.endswith("/twenty_test") or url.endswith("/test.db")
