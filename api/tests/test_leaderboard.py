from datetime import datetime, timedelta, timezone

import pytest

from api.routers.leaderboard import period_start
from api.tests.conftest import register
from api.tests.factories import add_game, make_user, user_id

UTC = timezone.utc
MINUTE = timedelta(minutes=1)


@pytest.fixture
def me(client):
    register(client, email="me@example.com", username="me_player")
    return user_id("me_player")


def board(client, period="all", limit=None):
    params = {"period": period} | ({"limit": limit} if limit else {})
    r = client.get("/api/leaderboard", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def names(data):
    return [e["username"] for e in data["entries"]]


# ---------- period boundaries (Asia/Kuala_Lumpur, UTC+8) ----------
@pytest.mark.parametrize(
    "now, daily, weekly",
    [
        # Thu 3 Dec 2026, 09:30 in KL
        (datetime(2026, 12, 3, 1, 30, tzinfo=UTC), datetime(2026, 12, 2, 16, tzinfo=UTC), datetime(2026, 11, 29, 16, tzinfo=UTC)),
        # UTC is still 2 Dec, but it's already 01:00 on 3 Dec in KL
        (datetime(2026, 12, 2, 17, 0, tzinfo=UTC), datetime(2026, 12, 2, 16, tzinfo=UTC), datetime(2026, 11, 29, 16, tzinfo=UTC)),
        # Sun 6 Dec 23:59 in KL: the week still started on Monday 30 Nov
        (datetime(2026, 12, 6, 15, 59, tzinfo=UTC), datetime(2026, 12, 5, 16, tzinfo=UTC), datetime(2026, 11, 29, 16, tzinfo=UTC)),
        # Mon 7 Dec 00:00 in KL: a new day and a new week
        (datetime(2026, 12, 6, 16, 0, tzinfo=UTC), datetime(2026, 12, 6, 16, tzinfo=UTC), datetime(2026, 12, 6, 16, tzinfo=UTC)),
    ],
)
def test_period_start_uses_kuala_lumpur_time(now, daily, weekly):
    assert period_start("daily", now) == daily
    assert period_start("weekly", now) == weekly
    assert period_start("all", now) is None


# ---------- periods ----------
def test_daily_weekly_and_all_time(client, me):
    today = period_start("daily")
    week = period_start("weekly")
    today_player, week_player, old_player = make_user("today"), make_user("this_week"), make_user("old_timer")

    add_game(today_player, "won", used=5, finished_at=today + MINUTE)
    add_game(old_player, "won", used=1, finished_at=week - MINUTE)  # last week
    if today - week >= 2 * MINUTE:  # today isn't Monday: "this week but not today" exists
        add_game(week_player, "won", used=10, finished_at=week + MINUTE)
        expected_weekly = ["today", "this_week"]
    else:
        add_game(week_player, "won", used=10, finished_at=week - 2 * MINUTE)
        expected_weekly = ["today"]
    add_game(old_player, "lost", finished_at=today - timedelta(days=30))

    assert names(board(client, "daily")) == ["today"]
    assert names(board(client, "weekly")) == expected_weekly
    assert names(board(client, "all")) == ["old_timer", "today", "this_week"]

    all_time = {e["username"]: e for e in board(client, "all")["entries"]}
    assert all_time["old_timer"] == {**all_time["old_timer"], "total_score": 195, "wins": 1, "games": 2}

    data = board(client, "daily")
    assert data["period"] == "daily" and data["timezone"] == "Asia/Kuala_Lumpur"
    assert datetime.fromisoformat(data["since"]) == today
    assert board(client, "all")["since"] is None


def test_only_finished_games_count(client, me):
    p = make_user("player")
    add_game(p, "playing")
    add_game(p, "lost")
    entry = board(client)["entries"][0]
    assert entry["games"] == 1 and entry["wins"] == 0 and entry["total_score"] == 0


# ---------- ranking ----------
def test_ranking_order_and_ties(client, me):
    now = datetime.now(UTC)
    big, wins2, wins1_early, wins1_late, zero_a, zero_b = (
        make_user(n) for n in ["big", "wins2", "early", "late", "zero_a", "zero_b"]
    )
    add_game(big, "won", used=1)  # 195
    add_game(wins2, "won", used=20)  # 100
    add_game(wins2, "won", used=10, hinted=True)  # 100 + 50 - 20 = 130 -> total 230
    add_game(wins1_early, "won", used=10, finished_at=now - timedelta(hours=3))  # 150
    add_game(wins1_late, "won", used=10, finished_at=now - timedelta(hours=1))  # 150, later last win
    add_game(zero_a, "lost")
    add_game(zero_b, "lost")

    entries = board(client)["entries"]
    by_name = {e["username"]: e for e in entries}
    assert by_name["wins2"]["total_score"] == 100 + 130
    assert by_name["early"]["total_score"] == by_name["late"]["total_score"] == 150

    order = [e["username"] for e in entries]
    assert order == ["wins2", "big", "early", "late", "zero_a", "zero_b"]
    assert [e["rank"] for e in entries] == [1, 2, 3, 4, 5, 5]  # exact ties share a rank


def test_equal_score_and_wins_earliest_last_win_first(client, me):
    now = datetime.now(UTC)
    a, b = make_user("aaa_late"), make_user("zzz_early")
    add_game(a, "won", used=10, finished_at=now - timedelta(minutes=5))
    add_game(b, "won", used=10, finished_at=now - timedelta(minutes=50))
    assert names(board(client)) == ["zzz_early", "aaa_late"]


def test_equal_score_tiebreak_on_wins(client, me):
    one, two = make_user("one_big_win"), make_user("two_small_wins")
    add_game(one, "won", used=4)  # 180
    add_game(one, "won", used=16, hinted=True)  # 100 -> one: 280 from 2 wins
    add_game(two, "won", used=16)  # 120
    add_game(two, "won", used=20, hinted=True)  # 80
    add_game(two, "won", used=20, hinted=True)  # 80 -> two: 280 from 3 wins
    entries = board(client)["entries"]
    assert [(e["username"], e["total_score"], e["wins"]) for e in entries] == [
        ("two_small_wins", 280, 3),
        ("one_big_win", 280, 2),
    ]


# ---------- me row, limit, auth ----------
def test_me_row_and_highlight(client, me):
    for i in range(3):
        add_game(make_user(f"pro{i}"), "won", used=1)
    data = board(client)
    assert data["me"] is None  # no finished games yet
    assert not any(e["is_me"] for e in data["entries"])

    add_game(me, "lost")
    data = board(client, limit=2)
    assert len(data["entries"]) == 2
    assert data["me"]["username"] == "me_player" and data["me"]["rank"] == 4 and data["me"]["is_me"] is True

    data = board(client)
    assert [e["is_me"] for e in data["entries"]] == [False, False, False, True]


def test_validation_and_auth(client):
    assert client.get("/api/leaderboard").status_code == 401
    register(client)
    assert client.get("/api/leaderboard", params={"period": "monthly"}).status_code == 422
    assert client.get("/api/leaderboard", params={"limit": 0}).status_code == 422
    assert client.get("/api/leaderboard", params={"limit": 101}).status_code == 422
    assert client.get("/api/leaderboard").json()["period"] == "all"


def test_played_game_appears_on_leaderboard(client, fake_llm):
    """End to end: win through the game API, then see the score on the board."""
    from api.db import engine
    from sqlalchemy import text
    from twenty import rules

    register(client)
    game_id = client.post("/api/games").json()["id"]
    with engine.connect() as conn:
        secret = conn.execute(text("SELECT secret_id FROM games WHERE id = :i"), {"i": game_id}).scalar_one()
    client.post(f"/api/games/{game_id}/turn", json={"action": "ask", "text": "Is it alive?"})
    client.post(f"/api/games/{game_id}/turn", json={"action": "guess", "text": rules.BY_ID[secret]["name"]})

    for period in ("daily", "weekly", "all"):
        data = board(client, period)
        assert data["me"] == {
            "rank": 1, "username": "alice", "in_game_id": data["me"]["in_game_id"],
            "total_score": 190, "wins": 1, "games": 1, "is_me": True,
        }
