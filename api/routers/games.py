from typing import Literal

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.db import get_db
from api.engine import VILLAGE_MAPS, GameEngine
from api.models import Game, User
from api.schemas import GameOut, NewGameIn, TurnIn, VillageOut
from api.security import current_user

router = APIRouter(prefix="/api/games", tags=["games"])


def game_engine(request: Request) -> GameEngine:
    engine = getattr(request.app.state, "game_engine", None)
    if engine is None:
        raise HTTPException(503, "The game engine is not available. Is the database reachable?")
    return engine


@router.post("", response_model=GameOut, status_code=201)
def start_game(
    body: NewGameIn | None = Body(default=None),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    engine: GameEngine = Depends(game_engine),
):
    body = body or NewGameIn()
    return engine.create(db, user, body.mode, body.level)


@router.get("/village", response_model=VillageOut)
def village_progress(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Game.level, Game.id)
        .where(Game.user_id == user.id, Game.mode == "village", Game.status == "playing")
        .order_by(Game.created_at)
    ).all()
    return {
        "unlocked": min(user.village_level, VILLAGE_MAPS),
        "completed": user.village_level > VILLAGE_MAPS,
        "maps": VILLAGE_MAPS,
        "active": {level: game_id for level, game_id in rows if level},  # newest wins
    }


@router.get("/active", response_model=GameOut)
def active_game(
    mode: Literal["classic", "village"] = "classic",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    engine: GameEngine = Depends(game_engine),
):
    game_id = db.scalar(
        select(Game.id)
        .where(Game.user_id == user.id, Game.status == "playing", Game.mode == mode)
        .order_by(Game.created_at.desc())
        .limit(1)
    )
    if game_id is None:
        raise HTTPException(404, "No game in progress.")
    return engine.view(db, user, game_id)


@router.get("/{game_id}", response_model=GameOut)
def get_game(
    game_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    engine: GameEngine = Depends(game_engine),
):
    return engine.view(db, user, game_id)


@router.post("/{game_id}/turn", response_model=GameOut)
def take_turn(
    game_id: str,
    body: TurnIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    engine: GameEngine = Depends(game_engine),
):
    # Missing text becomes "" so the engine's own rule ("Type between 2 and 200 characters.") applies.
    turn = {"action": "hint"} if body.action == "hint" else {"action": body.action, "text": body.text or ""}
    return engine.play(db, user, game_id, turn)
