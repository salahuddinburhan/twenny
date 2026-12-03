"""Insert users and finished games straight into the test DB (no LLM, exact timestamps)."""
import uuid
from datetime import datetime, timedelta, timezone

from api.db import SessionLocal
from api.models import Game, User
from api.scoring import score_for

_counter = iter(range(10_000))


def make_user(username: str) -> int:
    n = next(_counter)
    with SessionLocal() as db:
        user = User(
            email=f"{username.lower()}@example.com",
            username=username,
            in_game_id=f"TQ-F{n:05d}"[:9],
            password_hash="not-used",
        )
        db.add(user)
        db.commit()
        return user.id


def user_id(username: str) -> int:
    with SessionLocal() as db:
        return db.query(User).filter(User.username == username).one().id


def add_game(
    uid: int,
    status: str,
    used: int = 10,
    hinted: bool = False,
    finished_at: datetime | None = None,
    secret_id: str = "cat",
) -> str:
    finished_at = finished_at or datetime.now(timezone.utc)
    with SessionLocal() as db:
        game = Game(
            id=uuid.uuid4().hex,
            user_id=uid,
            secret_id=secret_id,
            status=status,
            used=used,
            hinted=hinted,
            score=None if status == "playing" else score_for(status, used, hinted),
            created_at=finished_at - timedelta(minutes=5),
            finished_at=None if status == "playing" else finished_at,
        )
        db.add(game)
        db.commit()
        return game.id
