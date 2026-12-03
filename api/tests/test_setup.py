"""First-run setup (BYOK): the key test, the settings file, masking, and the local-only guard."""
import json
import os
import stat
import sys

import pytest

from api import userconfig
from api.routers import setup as setup_router


@pytest.fixture
def fake_openai_check(monkeypatch):
    """No network: a key is 'valid' when it ends with 'good'."""
    calls = []

    def check(api_key, model):
        calls.append((api_key, model))
        return (True, "Key works!") if api_key.endswith("good") else (False, "OpenAI rejected this key.")

    monkeypatch.setattr(setup_router, "check_key", check)
    return calls


@pytest.fixture
def fresh_settings(monkeypatch):
    """Start each test with no saved settings and no key in the environment."""
    path = userconfig.settings_path()
    if path.exists():
        path.unlink()
    for key in userconfig.FILE_KEYS:
        if key != "JWT_SECRET":
            monkeypatch.delenv(key, raising=False)
    userconfig.refresh_caches()
    yield
    if path.exists():
        path.unlink()
    userconfig.refresh_caches()


def test_status_without_key(client, fresh_settings):
    body = client.get("/api/setup/status").json()
    assert body["configured"] is False
    assert body["key_hint"] is None
    assert body["email_enabled"] is False


def test_test_key_reports_result(client, fresh_settings, fake_openai_check):
    assert client.post("/api/setup/test-key", json={"api_key": "sk-bad"}).json()["ok"] is False
    assert client.post("/api/setup/test-key", json={"api_key": "sk-good"}).json()["ok"] is True


def test_save_refuses_a_bad_key(client, fresh_settings, fake_openai_check):
    r = client.post("/api/setup/save", json={"api_key": "sk-bad", "skip_email": True})
    assert r.status_code == 400
    assert not userconfig.settings_path().exists() or "OPENAI_API_KEY" not in userconfig.read_file()


def test_save_good_key_masks_it_and_writes_owner_only_file(client, fresh_settings, fake_openai_check):
    key = "sk-" + "proj-abcdefghijklmnop-good"  # fake; split so the secret scan stays quiet
    r = client.post("/api/setup/save", json={"api_key": key, "skip_email": True})
    assert r.status_code == 200
    body = r.json()
    assert body["configured"] is True
    assert body["key_hint"].endswith("good") and key not in json.dumps(body)  # never echoed back
    assert body["model"] == userconfig.DEFAULT_MODEL

    saved = json.loads(userconfig.settings_path().read_text())
    assert saved["OPENAI_API_KEY"] == key
    assert os.environ["OPENAI_API_KEY"] == key  # applied without a restart
    if sys.platform != "win32":
        assert stat.S_IMODE(userconfig.settings_path().stat().st_mode) == 0o600

    # the status endpoint only ever shows the masked key
    assert key not in client.get("/api/setup/status").text


def test_save_without_any_key_is_refused(client, fresh_settings, fake_openai_check):
    r = client.post("/api/setup/save", json={"skip_email": True})
    assert r.status_code == 400


def test_save_email_guesses_gmail_server(client, fresh_settings, fake_openai_check):
    r = client.post(
        "/api/setup/save",
        json={"api_key": "sk-good", "address": "me@gmail.com", "app_password": "abcd efgh ijkl mnop"},
    )
    body = r.json()
    assert body["email_enabled"] is True
    assert body["smtp_host"] == "smtp.gmail.com" and body["smtp_port"] == 587
    assert "abcd" not in r.text  # the app password is never sent back


def test_unknown_provider_needs_server(client, fresh_settings, fake_openai_check):
    r = client.post(
        "/api/setup/save",
        json={"api_key": "sk-good", "address": "me@example.org", "app_password": "x"},
    )
    assert r.status_code == 400
    r = client.post(
        "/api/setup/save",
        json={"api_key": "sk-good", "address": "me@example.org", "app_password": "x",
              "smtp_host": "mail.example.org", "smtp_port": 465},
    )
    assert r.json()["smtp_host"] == "mail.example.org"


def test_skip_email_clears_saved_email(client, fresh_settings, fake_openai_check):
    client.post("/api/setup/save", json={"api_key": "sk-good", "address": "me@gmail.com", "app_password": "pw"})
    body = client.post("/api/setup/save", json={"skip_email": True}).json()  # keeps the saved key
    assert body["configured"] is True and body["email_enabled"] is False


def test_setup_refuses_other_computers(client, fresh_settings):
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app, client=("192.168.1.50", 5000)) as remote:
        assert remote.get("/api/setup/status").status_code == 403
        assert remote.post("/api/setup/save", json={"skip_email": True}).status_code == 403


def test_unknown_host_header_is_refused(client):
    assert client.get("/api/health", headers={"host": "evil.example.com"}).status_code == 403


def test_writes_from_another_website_are_refused(client):
    r = client.post("/api/auth/login", json={"email": "a@b.co", "password": "x" * 8},
                    headers={"origin": "https://evil.example.com"})
    assert r.status_code == 403
    r = client.post("/api/auth/login", json={"email": "a@b.co", "password": "x" * 8},
                    headers={"origin": "http://127.0.0.1:8401"})
    assert r.status_code == 401  # reached the route: wrong password, but allowed origin


def test_rejected_key_during_a_game_gives_clear_message(client, fake_llm, monkeypatch):
    import httpx
    import openai

    import twenty.llm
    from api.tests.conftest import register

    register(client)
    game = client.post("/api/games").json()

    def rejected(system, user):
        response = httpx.Response(401, request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"))
        raise openai.AuthenticationError("Incorrect API key provided", response=response, body=None)

    monkeypatch.setattr(twenty.llm, "ask", rejected)
    r = client.post(f"/api/games/{game['id']}/turn", json={"action": "ask", "text": "Is it alive?"})
    assert r.status_code == 424
    assert "Settings" in r.json()["detail"]
