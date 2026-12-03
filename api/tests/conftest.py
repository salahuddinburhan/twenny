"""Tests run on a throwaway SQLite file by default (no Docker needed), like the installed game.

Set TEST_DATABASE=postgres to run them against PostgreSQL instead (database `twenty_test`
in the docker compose container; it is created on the first run).

The env vars are set before `api` is imported, so they override Game/.env and the player's
settings.json (SMTP is blanked so tests can never send a real email; the data folder is a
temp folder so tests never touch the real one).
"""
import os
import tempfile

import pytest

TEST_DB = "twenty_test"
USE_POSTGRES = os.environ.get("TEST_DATABASE", "sqlite").lower() == "postgres"
_tmp = tempfile.mkdtemp(prefix="twenny-tests-")

os.environ["TWENNY_DATA_DIR"] = _tmp
if USE_POSTGRES:
    os.environ["DATABASE_URL"] = f"postgresql+psycopg://twenty:twenty@localhost:5434/{TEST_DB}"
    os.environ["CHECKPOINT_DB_URL"] = f"postgresql://twenty:twenty@localhost:5434/{TEST_DB}"
else:
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
    os.environ["CHECKPOINT_DB_URL"] = f"sqlite:///{_tmp}/test-games.db"
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["SMTP_USER"] = ""
os.environ["SMTP_PASSWORD"] = ""
os.environ["FRONTEND_URL"] = "http://frontend.test"
os.environ["ALLOWED_HOSTS"] = "localhost,127.0.0.1,testserver"
os.environ["OPENAI_API_KEY"] = "sk-test-not-a-real-key"
os.environ["OPENAI_MODEL"] = "test-model"


def _ensure_test_db():
    import psycopg

    admin = os.environ.get("TEST_PG_ADMIN_URL", "postgresql://twenty:twenty@localhost:5434/twenty")
    with psycopg.connect(admin, autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB,)).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{TEST_DB}"')


if USE_POSTGRES:
    _ensure_test_db()


@pytest.fixture(autouse=True)
def clean_db():
    """Empty every app table and reset rate limits before each test."""
    import api.main  # noqa: F401  (imports all models)
    from api.db import Base, engine
    from api.security import forgot_limiter, login_limiter

    from api.db import create_schema

    create_schema()
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            names = ", ".join(t.name for t in Base.metadata.sorted_tables)
            conn.exec_driver_sql(f"TRUNCATE {names} RESTART IDENTITY CASCADE")
        else:
            for table in reversed(Base.metadata.sorted_tables):
                conn.exec_driver_sql(f"DELETE FROM {table.name}")
    login_limiter.reset()
    forgot_limiter.reset()
    yield


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def outbox(monkeypatch):
    """Captures password reset emails instead of sending them."""
    from api import mailer

    sent = []
    monkeypatch.setattr(mailer, "send_reset_email", lambda to, username, link: sent.append({"to": to, "link": link}))
    return sent


def register(client, email="alice@example.com", username="alice", password="password123"):
    return client.post("/api/auth/register", json={"email": email, "username": username, "password": password})


@pytest.fixture(autouse=True)
def no_real_llm(monkeypatch):
    """Safety net: any test that reaches OpenAI without `fake_llm` fails loudly."""
    import twenty.llm

    def refuse(system, user):
        raise AssertionError("A test tried to call the real LLM. Use the fake_llm fixture.")

    monkeypatch.setattr(twenty.llm, "ask", refuse)


@pytest.fixture
def fake_llm(monkeypatch):
    """Mocks the LLM by patching twenty.llm.ask (the engine's ask_json calls it).

    Set fake_llm["answer"] to choose the host's next reply; fake_llm["calls"] counts calls.
    """
    import json

    import twenty.llm

    state = {"answer": "yes", "hint": "It is often found somewhere nice.", "calls": 0, "fail": False}

    def fake_ask(system, user):
        state["calls"] += 1
        if state["fail"]:
            raise ConnectionError("OpenAI is down")
        if "fields: hint" in system:
            return json.dumps({"hint": state["hint"]})
        return json.dumps({"answer": state["answer"]})

    monkeypatch.setattr(twenty.llm, "ask", fake_ask)
    return state
