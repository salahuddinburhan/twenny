import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.db import engine
from api.main import app
from api.scoring import score_for
from api.tests.conftest import register
from twenty import rules


# ---------- helpers ----------
def secret_of(game_id: str) -> dict:
    with engine.connect() as conn:
        sid = conn.execute(text("SELECT secret_id FROM games WHERE id = :id"), {"id": game_id}).scalar_one()
    return rules.BY_ID[sid]


def row_of(game_id: str) -> dict:
    with engine.connect() as conn:
        return dict(conn.execute(text("SELECT * FROM games WHERE id = :id"), {"id": game_id}).mappings().one())


def turn(client, game_id, action, text=None):
    body = {"action": action} if text is None else {"action": action, "text": text}
    return client.post(f"/api/games/{game_id}/turn", json=body)


@pytest.fixture
def player(client):
    register(client)
    return client


@pytest.fixture
def game(player, fake_llm):
    r = player.post("/api/games")
    assert r.status_code == 201
    return r.json()


def assert_secret_hidden(view: dict, game_id: str):
    secret = secret_of(game_id)
    assert view["answer"] is None
    dumped = json.dumps(view).lower()
    assert "secret" not in dumped
    for name in [secret["name"], *secret["aliases"]]:
        assert f'"{name.lower()}"' not in dumped and f"it was {name.lower()}" not in dumped


# ---------- scoring ----------
@pytest.mark.parametrize(
    "status, used, hinted, expected",
    [
        ("won", 1, False, 195),
        ("won", 10, False, 150),
        ("won", 12, True, 120),
        ("won", 20, False, 100),
        ("won", 20, True, 80),
        ("lost", 20, False, 0),
        ("lost", 20, True, 0),
    ],
)
def test_score_formula(status, used, hinted, expected):
    assert score_for(status, used, hinted) == expected


# ---------- starting and viewing ----------
def test_start_game_returns_view_without_secret(player, game):
    assert game["status"] == "playing"
    assert game["used"] == 0 and game["max"] == 20
    assert game["history"] == [] and game["hint_ready"] is False
    assert game["category"] == secret_of(game["id"])["category"]
    assert game["score"] is None
    assert_secret_hidden(game, game["id"])
    row = row_of(game["id"])
    assert row["status"] == "playing" and row["used"] == 0 and row["finished_at"] is None


def test_games_require_login(client, fake_llm):
    assert client.post("/api/games").status_code == 401
    assert client.get("/api/games/active").status_code == 401


def test_get_game_owner_only(player, game):
    assert player.get(f"/api/games/{game['id']}").status_code == 200
    with TestClient(app) as other:
        register(other, email="bob@example.com", username="bob")
        assert other.get(f"/api/games/{game['id']}").status_code == 404
        assert turn(other, game["id"], "ask", "Is it alive?").status_code == 404
    assert player.get("/api/games/" + "0" * 32).status_code == 404
    assert player.get("/api/games/not-a-game-id").status_code == 404


def test_active_game(player, fake_llm):
    assert player.get("/api/games/active").status_code == 404
    first = player.post("/api/games").json()
    second = player.post("/api/games").json()
    assert player.get("/api/games/active").json()["id"] == second["id"]
    turn(player, second["id"], "guess", secret_of(second["id"])["name"])
    assert player.get("/api/games/active").json()["id"] == first["id"]
    turn(player, first["id"], "guess", secret_of(first["id"])["name"])
    assert player.get("/api/games/active").status_code == 404


# ---------- turns ----------
def test_ask_updates_history_and_db(player, game, fake_llm):
    fake_llm["answer"] = "sometimes"
    r = turn(player, game["id"], "ask", "  Is it   alive? ")
    assert r.status_code == 200
    view = r.json()
    assert view["used"] == 1
    assert view["history"] == [{"who": "you", "text": "Is it alive?"}, {"who": "host", "text": "sometimes"}]
    assert_secret_hidden(view, game["id"])
    assert row_of(game["id"])["used"] == 1


def test_wrong_guess_counts_a_turn(player, game):
    view = turn(player, game["id"], "guess", "definitely not this").json()
    assert view["status"] == "playing" and view["used"] == 1
    assert view["history"][-1]["who"] == "host"
    assert_secret_hidden(view, game["id"])


def test_correct_guess_wins_and_scores(player, game):
    turn(player, game["id"], "ask", "Is it alive?")
    turn(player, game["id"], "ask", "Is it big?")
    view = turn(player, game["id"], "guess", secret_of(game["id"])["name"].upper()).json()
    assert view["status"] == "won" and view["used"] == 3
    assert view["answer"] == secret_of(game["id"])["name"]
    assert view["score"] == 100 + (20 - 3) * 5
    row = row_of(game["id"])
    assert row["status"] == "won" and row["score"] == view["score"] and row["finished_at"] is not None
    assert player.get(f"/api/games/{game['id']}").json()["score"] == view["score"]


def test_hint_rules_and_penalty(player, game, fake_llm):
    early = turn(player, game["id"], "hint")
    assert early.status_code == 400 and "unlocks" in early.json()["detail"]

    for i in range(rules.HINT_AFTER):
        turn(player, game["id"], "ask", f"Question number {i}?")
    assert player.get(f"/api/games/{game['id']}").json()["hint_ready"] is True

    view = turn(player, game["id"], "hint").json()
    assert view["used"] == 11 and view["hint_ready"] is False
    assert view["history"][-1]["text"].startswith("Hint:")
    assert bool(row_of(game["id"])["hinted"]) is True  # SQLite returns 1

    again = turn(player, game["id"], "hint")
    assert again.status_code == 400 and "already" in again.json()["detail"]

    won = turn(player, game["id"], "guess", secret_of(game["id"])["name"]).json()
    assert won["status"] == "won" and won["used"] == 12
    assert won["score"] == 100 + (20 - 12) * 5 - 20


def test_losing_after_twenty_turns(player, game):
    for i in range(rules.MAX_QUESTIONS - 1):
        assert turn(player, game["id"], "ask", f"Question {i}?").json()["status"] == "playing"
    view = turn(player, game["id"], "guess", "a wrong guess").json()
    assert view["status"] == "lost" and view["used"] == 20
    assert view["answer"] == secret_of(game["id"])["name"]
    assert view["score"] == 0
    row = row_of(game["id"])
    assert row["status"] == "lost" and row["score"] == 0 and row["finished_at"] is not None

    over = turn(player, game["id"], "ask", "One more?")
    assert over.status_code == 400 and "Game Over" in over.json()["detail"]


@pytest.mark.parametrize(
    "body, status",
    [
        ({"action": "ask", "text": "a"}, 400),
        ({"action": "ask", "text": "x" * 201}, 400),
        ({"action": "ask"}, 400),
        ({"action": "guess", "text": "   "}, 400),
        ({"action": "dance", "text": "hello"}, 422),
    ],
)
def test_bad_moves(player, game, body, status):
    r = player.post(f"/api/games/{game['id']}/turn", json=body)
    assert r.status_code == status
    if status == 400:
        assert "between 2 and 200" in r.json()["detail"]
    assert row_of(game["id"])["used"] == 0


def test_llm_failure_does_not_count_a_turn(player, game, fake_llm):
    fake_llm["fail"] = True
    r = turn(player, game["id"], "ask", "Is it alive?")
    assert r.status_code == 502
    fake_llm["fail"] = False
    view = turn(player, game["id"], "ask", "Is it alive?").json()
    assert view["used"] == 1 and len(view["history"]) == 2


# ---------- restart scenario ----------
def test_game_survives_restart(fake_llm):
    """Game state lives in PostgreSQL: a brand-new app + Store picks up where we left off."""
    with TestClient(app) as before:
        register(before)
        game_id = before.post("/api/games").json()["id"]
        turn(before, game_id, "ask", "Is it alive?")
        fake_llm["answer"] = "no"
        snapshot = turn(before, game_id, "ask", "Is it made of metal?").json()
        cookies = dict(before.cookies)
    # leaving the block shuts the app down: the engine, its Store and its connection pool are gone

    with TestClient(app, cookies=cookies) as after:
        store = app.state.game_engine.store
        assert game_id not in store.secrets  # fresh, empty Store

        assert after.get(f"/api/games/{game_id}").json() == snapshot
        assert after.get("/api/games/active").json()["id"] == game_id
        assert game_id in store.secrets  # restored from the games table

        view = turn(after, game_id, "ask", "Is it bigger than a car?").json()
        assert view["used"] == 3 and len(view["history"]) == 6
        won = turn(after, game_id, "guess", secret_of(game_id)["name"]).json()
        assert won["status"] == "won" and won["score"] == 100 + (20 - 4) * 5
