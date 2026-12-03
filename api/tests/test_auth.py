import re

import pytest
from sqlalchemy import text

from api import security
from api.db import SessionLocal, engine
from api.models import User
from api.tests.conftest import register

ID_RE = re.compile(r"^TQ-[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}$")


# ---------- register / login / logout ----------
def test_register_returns_user_and_logs_in(client):
    r = register(client, email="  Alice@Example.COM ")
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "alice@example.com"
    assert body["username"] == "alice"
    assert ID_RE.match(body["in_game_id"])
    assert "password" not in str(body) and "hash" not in str(body)

    cookie = r.headers["set-cookie"].lower()
    assert security.COOKIE_NAME in cookie and "httponly" in cookie and "samesite=lax" in cookie

    me = client.get("/api/me")
    assert me.status_code == 200 and me.json()["in_game_id"] == body["in_game_id"]


def test_password_is_hashed_with_bcrypt(client):
    register(client)
    with SessionLocal() as db:
        user = db.query(User).one()
    assert user.password_hash.startswith("$2") and "password123" not in user.password_hash


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "username": "bob", "password": "password123"},
        {"email": "b@example.com", "username": "ab", "password": "password123"},
        {"email": "b@example.com", "username": "a" * 21, "password": "password123"},
        {"email": "b@example.com", "username": "bad name!", "password": "password123"},
        {"email": "b@example.com", "username": "bob", "password": "short"},
    ],
)
def test_register_validation(client, payload):
    assert client.post("/api/auth/register", json=payload).status_code == 422


def test_duplicate_email_is_case_insensitive(client):
    register(client)
    r = register(client, email="ALICE@example.com", username="alice2")
    assert r.status_code == 409 and "email" in r.json()["detail"].lower()


def test_duplicate_username_is_case_insensitive(client):
    register(client)
    r = register(client, email="other@example.com", username="ALICE")
    assert r.status_code == 409 and "username" in r.json()["detail"].lower()


def test_login_and_logout(client):
    register(client)
    client.post("/api/auth/logout")
    assert client.get("/api/me").status_code == 401

    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrongpass1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "password123"}).status_code == 401

    r = client.post("/api/auth/login", json={"email": "ALICE@example.com", "password": "password123"})
    assert r.status_code == 200 and r.json()["username"] == "alice"
    assert client.get("/api/me").status_code == 200

    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/me").status_code == 401


def test_me_rejects_tampered_or_missing_token(client):
    assert client.get("/api/me").status_code == 401
    client.cookies.set(security.COOKIE_NAME, "not.a.jwt")
    assert client.get("/api/me").status_code == 401


def test_login_rate_limit(client):
    register(client)
    bad = {"email": "alice@example.com", "password": "wrongpass1"}
    for _ in range(security.login_limiter.limit):
        assert client.post("/api/auth/login", json=bad).status_code == 401
    assert client.post("/api/auth/login", json=bad).status_code == 429


# ---------- in-game ID ----------
def test_in_game_ids_are_unique_and_well_formed(client):
    ids = set()
    for i in range(15):
        r = register(client, email=f"user{i}@example.com", username=f"user{i}")
        assert r.status_code == 201
        ids.add(r.json()["in_game_id"])
    assert len(ids) == 15 and all(ID_RE.match(i) for i in ids)


def test_generator_never_uses_confusable_characters():
    for _ in range(500):
        assert not set(security.new_in_game_id()[3:]) & set("0O1I")


def test_in_game_id_collision_retries(client, monkeypatch):
    first = register(client).json()["in_game_id"]
    draws = iter([first, first, "TQ-ABCDEF"])
    monkeypatch.setattr(security, "new_in_game_id", lambda: next(draws))
    r = register(client, email="bob@example.com", username="bob")
    assert r.status_code == 201 and r.json()["in_game_id"] == "TQ-ABCDEF"


def test_in_game_id_gives_up_after_five_collisions(client, monkeypatch):
    first = register(client).json()["in_game_id"]
    monkeypatch.setattr(security, "new_in_game_id", lambda: first)
    assert register(client, email="bob@example.com", username="bob").status_code == 503


def test_in_game_id_is_immutable_in_the_database(client):
    register(client)
    with pytest.raises(Exception, match="immutable"):
        with engine.begin() as conn:
            conn.execute(text("UPDATE users SET in_game_id = 'TQ-ZZZZZZ'"))


# ---------- forgot / reset password ----------
def _token(link: str) -> str:
    assert link.startswith("http://frontend.test/reset-password?token=")
    return link.split("token=", 1)[1]


def test_forgot_password_does_not_reveal_accounts(client, outbox):
    register(client)
    known = client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    unknown = client.post("/api/auth/forgot-password", json={"email": "ghost@example.com"})
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert [m["to"] for m in outbox] == ["alice@example.com"]


def test_reset_token_is_stored_hashed(client, outbox):
    register(client)
    client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    token = _token(outbox[0]["link"])
    with engine.connect() as conn:
        stored = conn.execute(text("SELECT token_hash FROM password_reset_tokens")).scalar_one()
    assert stored == security.hash_token(token) and stored != token


def test_reset_password_flow_is_single_use(client, outbox):
    register(client)
    client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    token = _token(outbox[0]["link"])

    r = client.post("/api/auth/reset-password", json={"token": token, "new_password": "brandnew123"})
    assert r.status_code == 200

    # old session is signed out, old password fails, new one works
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "password123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "brandnew123"}).status_code == 200

    again = client.post("/api/auth/reset-password", json={"token": token, "new_password": "another123"})
    assert again.status_code == 400


def test_reset_token_expires(client, outbox):
    register(client)
    client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    token = _token(outbox[0]["link"])
    from datetime import datetime, timedelta, timezone

    from api.models import PasswordResetToken

    with SessionLocal() as db:  # works on SQLite and PostgreSQL
        for row in db.query(PasswordResetToken):
            row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    r = client.post("/api/auth/reset-password", json={"token": token, "new_password": "brandnew123"})
    assert r.status_code == 400


def test_reset_token_lasts_thirty_minutes(client, outbox):
    register(client)
    client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    from api.models import PasswordResetToken

    with SessionLocal() as db:
        row = db.query(PasswordResetToken).one()
        minutes = (row.expires_at - row.created_at).total_seconds() / 60
    assert 29.9 < minutes <= 30.1


def test_newer_reset_link_replaces_older_one(client, outbox):
    register(client)
    client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    old, new = _token(outbox[0]["link"]), _token(outbox[1]["link"])
    assert client.post("/api/auth/reset-password", json={"token": old, "new_password": "brandnew123"}).status_code == 400
    assert client.post("/api/auth/reset-password", json={"token": new, "new_password": "brandnew123"}).status_code == 200


def test_reset_with_bogus_token(client):
    r = client.post("/api/auth/reset-password", json={"token": "x" * 43, "new_password": "brandnew123"})
    assert r.status_code == 400


def test_forgot_password_rate_limit(client, outbox):
    for _ in range(security.forgot_limiter.limit):
        assert client.post("/api/auth/forgot-password", json={"email": "a@example.com"}).status_code == 200
    assert client.post("/api/auth/forgot-password", json={"email": "a@example.com"}).status_code == 429


# ---------- mailer ----------
def test_mailer_logs_link_when_smtp_missing(caplog):
    from api import mailer

    with caplog.at_level("WARNING"):
        mailer.send_reset_email("a@example.com", "alice", "http://frontend.test/reset-password?token=abc")
    assert "token=abc" in caplog.text and "SMTP is not configured" in caplog.text


def test_mailer_uses_starttls_and_login(monkeypatch):
    from api import mailer
    from api.config import get_settings

    calls = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            calls.append(("connect", host, port))

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def starttls(self, context):
            calls.append(("starttls",))

        def login(self, user, password):
            calls.append(("login", user))

        def send_message(self, msg):
            calls.append(("send", msg["To"], msg["Subject"]))
            assert "reset-password?token=abc" in msg.get_body(("html",)).get_content()

    s = get_settings()
    monkeypatch.setattr(s, "smtp_user", "sender@gmail.com")
    monkeypatch.setattr(s, "smtp_password", "app-password")
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    mailer.send_reset_email("a@example.com", "alice", "http://frontend.test/reset-password?token=abc")
    assert calls[0] == ("connect", "smtp.gmail.com", 587)
    assert [c[0] for c in calls] == ["connect", "starttls", "login", "send"]
    assert calls[3][1] == "a@example.com"
