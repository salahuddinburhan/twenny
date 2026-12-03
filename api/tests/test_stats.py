from datetime import datetime, timedelta, timezone

import pytest

from api.tests.conftest import register
from api.tests.factories import add_game, make_user, user_id
from twenty import rules


@pytest.fixture
def me(client):
    register(client)
    return user_id("alice")


def stats(client):
    r = client.get("/api/stats/me")
    assert r.status_code == 200, r.text
    return r.json()


def play_sequence(uid, results, start=None):
    """results: list of (status, used, hinted, secret_id), oldest first, one minute apart."""
    start = start or datetime.now(timezone.utc) - timedelta(days=1)
    return [
        add_game(uid, status, used=used, hinted=hinted, secret_id=secret, finished_at=start + timedelta(minutes=i))
        for i, (status, used, hinted, secret) in enumerate(results)
    ]


def test_requires_login(client):
    assert client.get("/api/stats/me").status_code == 401


def test_empty_stats(client, me):
    s = stats(client)
    assert s["games_played"] == s["wins"] == s["losses"] == s["total_score"] == 0
    assert s["win_rate"] == 0.0 and s["hint_usage_rate"] == 0.0
    assert s["avg_turns_per_win"] is None and s["best_score"] is None
    assert s["current_win_streak"] == s["best_win_streak"] == 0
    assert s["last_10"] == []
    categories = {c["category"] for c in s["wins_by_category"]}
    assert categories == {x["category"] for x in rules.SECRETS}
    assert all(c["wins"] == c["played"] == 0 for c in s["wins_by_category"])


def test_full_stats(client, me):
    play_sequence(
        me,
        [
            ("won", 4, False, "cat"),  # 180
            ("won", 10, True, "dog"),  # 130
            ("lost", 20, False, "tree"),  # 0
            ("won", 6, False, "cat"),  # 170
            ("won", 12, True, "eagle"),  # 120
            ("won", 8, False, "rose"),  # 160
        ],
    )
    add_game(me, "playing")  # in progress: ignored
    add_game(make_user("someone_else"), "won", used=1)  # other players: ignored

    s = stats(client)
    assert s["games_played"] == 6 and s["wins"] == 5 and s["losses"] == 1
    assert s["win_rate"] == round(5 / 6, 3)
    assert s["avg_turns_per_win"] == round((4 + 10 + 6 + 12 + 8) / 5, 1)
    assert s["best_score"] == 180
    assert s["total_score"] == 180 + 130 + 170 + 120 + 160
    assert s["current_win_streak"] == 3
    assert s["best_win_streak"] == 3
    assert s["hint_usage_rate"] == round(2 / 6, 3)

    assert [g["answer"] for g in s["last_10"]] == ["rose", "eagle", "cat", "tree", "dog", "cat"]  # newest first
    first = s["last_10"][0]
    assert first == {**first, "status": "won", "score": 160, "used": 8, "hinted": False, "category": "plant"}

    cats = {c["category"]: c for c in s["wins_by_category"]}
    assert cats["animal"] == {"category": "animal", "played": 4, "wins": 4}
    assert cats["plant"] == {"category": "plant", "played": 2, "wins": 1}
    assert cats["vehicle"]["played"] == 0


@pytest.mark.parametrize(
    "sequence, current, best",
    [
        ("WWLWWW", 3, 3),
        ("WWWWLW", 1, 4),
        ("WWWL", 0, 3),
        ("LLL", 0, 0),
        ("W", 1, 1),
    ],
)
def test_win_streaks(client, me, sequence, current, best):
    play_sequence(me, [("won" if c == "W" else "lost", 10, False, "cat") for c in sequence])
    s = stats(client)
    assert (s["current_win_streak"], s["best_win_streak"]) == (current, best)


def test_last_10_is_capped(client, me):
    ids = play_sequence(me, [("won", 10, False, "cat")] * 13)
    s = stats(client)
    assert len(s["last_10"]) == 10
    assert [g["game_id"] for g in s["last_10"]] == list(reversed(ids))[:10]
    assert s["games_played"] == 13
