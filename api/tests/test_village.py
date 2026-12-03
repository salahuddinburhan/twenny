"""Village Adventure: maps unlock one by one, and only by winning the newest map."""
from sqlalchemy import text

from api.db import engine
from api.tests.conftest import register
from twenty import rules


def _secret(game_id):
    with engine.connect() as conn:
        sid = conn.execute(text("SELECT secret_id FROM games WHERE id = :i"), {"i": game_id}).scalar_one()
    return rules.BY_ID[sid]["name"]


def _win(client, level):
    game = client.post("/api/games", json={"mode": "village", "level": level}).json()
    r = client.post(f"/api/games/{game['id']}/turn", json={"action": "guess", "text": _secret(game["id"])})
    assert r.json()["status"] == "won"
    return r.json()


def test_starts_on_map_one(client, fake_llm):
    register(client)
    v = client.get("/api/games/village").json()
    assert v == {"unlocked": 1, "completed": False, "maps": 10, "active": {}}
    assert client.get("/api/me").json()["village_level"] == 1


def test_locked_map_is_refused(client, fake_llm):
    register(client)
    assert client.post("/api/games", json={"mode": "village", "level": 2}).status_code == 403


def test_win_unlocks_next_map_and_game_carries_mode(client, fake_llm):
    register(client)
    won = _win(client, 1)
    assert won["mode"] == "village" and won["level"] == 1 and won["score"] > 0
    assert client.get("/api/games/village").json()["unlocked"] == 2


def test_replaying_an_old_map_does_not_skip_ahead(client, fake_llm):
    register(client)
    _win(client, 1)
    _win(client, 1)
    assert client.get("/api/games/village").json()["unlocked"] == 2


def test_losing_keeps_the_map_locked(client, fake_llm):
    register(client)
    game = client.post("/api/games", json={"mode": "village", "level": 1}).json()
    for _ in range(20):
        r = client.post(f"/api/games/{game['id']}/turn", json={"action": "guess", "text": "definitely not it"})
    assert r.json()["status"] == "lost"
    assert client.get("/api/games/village").json()["unlocked"] == 1


def test_all_ten_maps_complete_the_village(client, fake_llm):
    register(client)
    for level in range(1, 11):
        _win(client, level)
    v = client.get("/api/games/village").json()
    assert v["completed"] is True and v["unlocked"] == 10


def test_active_village_game_is_listed_and_separate_from_classic(client, fake_llm):
    register(client)
    village = client.post("/api/games", json={"mode": "village", "level": 1}).json()
    assert client.get("/api/games/village").json()["active"] == {"1": village["id"]}
    assert client.get("/api/games/active").status_code == 404  # classic resume ignores village games
    classic = client.post("/api/games").json()
    assert classic["mode"] == "classic" and classic["level"] is None
    assert client.get("/api/games/active").json()["id"] == classic["id"]
