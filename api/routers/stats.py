from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.db import get_db
from api.models import Game, User
from api.schemas import StatsOut
from api.security import current_user
from twenty import rules

router = APIRouter(prefix="/api/stats", tags=["stats"])

CATEGORIES = sorted({s["category"] for s in rules.SECRETS})


def _rate(part: int, whole: int) -> float:
    return round(part / whole, 3) if whole else 0.0


@router.get("/me", response_model=StatsOut)
def my_stats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    games = db.scalars(
        select(Game)
        .where(Game.user_id == user.id, Game.status.in_(("won", "lost")), Game.finished_at.is_not(None))
        .order_by(Game.finished_at, Game.created_at)
    ).all()  # oldest -> newest; in-progress games are not counted

    played = len(games)
    won = [g for g in games if g.status == "won"]

    best_streak = run = 0
    for g in games:
        run = run + 1 if g.status == "won" else 0
        best_streak = max(best_streak, run)
    current_streak = 0
    for g in reversed(games):
        if g.status != "won":
            break
        current_streak += 1

    by_category = {c: {"category": c, "played": 0, "wins": 0} for c in CATEGORIES}
    for g in games:
        cat = rules.BY_ID[g.secret_id]["category"]
        by_category.setdefault(cat, {"category": cat, "played": 0, "wins": 0})
        by_category[cat]["played"] += 1
        by_category[cat]["wins"] += g.status == "won"

    last_10 = [
        {
            "game_id": g.id,
            "status": g.status,
            "score": g.score or 0,
            "used": g.used,
            "hinted": g.hinted,
            "category": rules.BY_ID[g.secret_id]["category"],
            "answer": rules.BY_ID[g.secret_id]["name"],  # safe: these games are finished
            "finished_at": g.finished_at,
        }
        for g in reversed(games[-10:])
    ]

    return {
        "games_played": played,
        "wins": len(won),
        "losses": played - len(won),
        "win_rate": _rate(len(won), played),
        "avg_turns_per_win": round(sum(g.used for g in won) / len(won), 1) if won else None,
        "best_score": max(g.score or 0 for g in games) if games else None,
        "total_score": sum(g.score or 0 for g in games),
        "current_win_streak": current_streak,
        "best_win_streak": best_streak,
        "hint_usage_rate": _rate(sum(g.hinted for g in games), played),
        "last_10": last_10,
        "wins_by_category": list(by_category.values()),
    }
