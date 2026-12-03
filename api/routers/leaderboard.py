from datetime import datetime, time, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.config import get_settings
from api.db import get_db
from api.models import Game, User
from api.schemas import LeaderboardOut
from api.security import current_user

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])

Period = Literal["daily", "weekly", "all"]
FINISHED = ("won", "lost")


def period_start(period: Period, now: datetime | None = None) -> datetime | None:
    """Start of the period in UTC, using the configured local timezone (Asia/Kuala_Lumpur).

    daily  = since today's local midnight
    weekly = since Monday 00:00 local time
    all    = no limit (None)
    """
    if period == "all":
        return None
    tz = ZoneInfo(get_settings().timezone)
    local_now = (now or datetime.now(timezone.utc)).astimezone(tz)
    start = datetime.combine(local_now.date(), time.min, tzinfo=tz)
    if period == "weekly":
        start -= timedelta(days=local_now.weekday())  # Monday = 0
    return start.astimezone(timezone.utc)


@router.get("", response_model=LeaderboardOut)
def leaderboard(
    period: Period = "all",
    limit: int = Query(50, ge=1, le=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    since = period_start(period)
    conditions = [Game.status.in_(FINISHED), Game.finished_at.is_not(None)]
    if since is not None:
        conditions.append(Game.finished_at >= since)
    won = Game.status == "won"

    totals = (
        select(
            Game.user_id.label("user_id"),
            func.coalesce(func.sum(Game.score), 0).label("total_score"),
            func.count().filter(won).label("wins"),
            func.count().label("games"),
            func.max(Game.finished_at).filter(won).label("last_win"),
        )
        .where(*conditions)
        .group_by(Game.user_id)
        .subquery()
    )
    # Ranking: total score (desc) -> wins (desc) -> earliest last win. Exact ties share a rank.
    ranked = (
        select(
            totals,
            User.username,
            User.in_game_id,
            func.rank()
            .over(order_by=(totals.c.total_score.desc(), totals.c.wins.desc(), totals.c.last_win.asc().nulls_last()))
            .label("rank"),
        )
        .join(User, User.id == totals.c.user_id)
        .subquery()
    )

    def entry(row) -> dict:
        return {
            "rank": row.rank,
            "username": row.username,
            "in_game_id": row.in_game_id,
            "total_score": row.total_score,
            "wins": row.wins,
            "games": row.games,
            "is_me": row.user_id == user.id,
        }

    top = db.execute(select(ranked).order_by(ranked.c.rank, func.lower(ranked.c.username)).limit(limit)).all()
    me = db.execute(select(ranked).where(ranked.c.user_id == user.id)).first()
    return {
        "period": period,
        "since": since,
        "timezone": get_settings().timezone,
        "entries": [entry(r) for r in top],
        "me": entry(me) if me else None,
    }
