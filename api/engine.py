"""Persistent wrapper around the unchanged `twenty.game.Store`.

- LangGraph state lives in the database instead of memory (SqliteSaver for the embedded
  file, PostgresSaver for PostgreSQL): we swap `store.graph` from outside the class;
  `twenty/` itself is not edited.
- `store.secrets` / `store.locks` are in-memory, so they are restored from the
  `games` table whenever a game is touched (e.g. after an API restart).
- Game rules stay entirely inside the engine; this module only maps results to
  DB rows and HTTP errors.
"""
import logging
import re
import sqlite3
import threading
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.models import Game, User
from api.scoring import score_for
from api.security import utcnow
from twenty import rules
from twenty.game import Store
from twenty.graph import build_graph

log = logging.getLogger("uvicorn.error")
GAME_ID = re.compile(r"^[0-9a-f]{32}$")


KEY_REJECTED = (
    "OpenAI rejected your API key (it may be wrong, revoked, or out of credit). "
    "Open Settings and update your key."
)
VILLAGE_MAPS = 10


def _key_problem(exc: BaseException) -> bool:
    """True when OpenAI refused the key itself (not a passing network hiccup)."""
    try:
        import openai
    except ImportError:  # pragma: no cover
        return False
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        if isinstance(exc, (openai.AuthenticationError, openai.PermissionDeniedError)):
            return True
        if isinstance(exc, openai.RateLimitError) and "insufficient_quota" in str(exc):
            return True
        if isinstance(exc, RuntimeError) and "OPENAI_API_KEY is not set" in str(exc):
            return True
        exc = exc.__cause__ or exc.__context__
    return False


def _open_saver(conninfo: str):
    """A LangGraph checkpointer for the embedded SQLite file or for PostgreSQL."""
    if conninfo.startswith("sqlite"):
        from langgraph.checkpoint.sqlite import SqliteSaver

        path = Path(conninfo.removeprefix("sqlite:///"))
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path), check_same_thread=False, timeout=30)
        conn.execute("PRAGMA journal_mode=WAL")
        saver = SqliteSaver(conn)
        saver.setup()
        return saver, conn.close

    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(
        conninfo,
        min_size=1,
        max_size=10,
        open=True,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    )
    try:
        saver = PostgresSaver(pool)
        saver.setup()  # creates the LangGraph checkpoint tables once
    except Exception:
        pool.close()
        raise
    return saver, pool.close


class GameEngine:
    def __init__(self, conninfo: str):
        saver, self._close = _open_saver(conninfo)
        self.store = Store()
        self.store.graph = build_graph(saver)  # attribute swap; the class is untouched
        self._registry = threading.Lock()

    def close(self) -> None:
        self._close()

    # ---------- helpers ----------
    def _own_game(self, db: Session, user: User, game_id: str, lock_row: bool = False) -> Game:
        if not GAME_ID.fullmatch(game_id):
            raise HTTPException(404, "Game not found.")
        query = select(Game).where(Game.id == game_id, Game.user_id == user.id)
        if lock_row:
            query = query.with_for_update()  # also serialises turns across API processes
        game = db.scalar(query)
        if game is None:
            raise HTTPException(404, "Game not found.")
        with self._registry:  # restore in-memory engine data after a restart
            self.store.secrets.setdefault(game.id, game.secret_id)
            self.store.locks.setdefault(game.id, threading.Lock())
        return game

    @staticmethod
    def _out(game: Game, view: dict) -> dict:
        return {**view, "score": game.score, "mode": game.mode, "level": game.level}

    # ---------- operations ----------
    def create(self, db: Session, user: User, mode: str = "classic", level: int | None = None) -> dict:
        if mode == "village":
            if level is None or not 1 <= level <= min(user.village_level, VILLAGE_MAPS):
                raise HTTPException(403, "That map is still locked. Win the earlier maps first.")
        else:
            level = None
        with self._registry:
            game_id = self.store.create()
        game = Game(
            id=game_id,
            user_id=user.id,
            secret_id=self.store.secrets[game_id],
            status="playing",
            used=0,
            hinted=False,
            mode=mode,
            level=level,
        )
        db.add(game)
        db.commit()
        return self._out(game, self.store.view(game_id))

    def view(self, db: Session, user: User, game_id: str) -> dict:
        game = self._own_game(db, user, game_id)
        return self._out(game, self.store.view(game_id))

    def play(self, db: Session, user: User, game_id: str, turn: dict) -> dict:
        game = self._own_game(db, user, game_id, lock_row=True)
        with self.store.locks[game_id]:
            try:
                view = self.store.play(game_id, turn)
            except rules.BadMove as e:
                db.rollback()
                raise HTTPException(400, str(e))
            except Exception as e:
                db.rollback()
                if _key_problem(e):
                    log.warning("OpenAI rejected the API key (game %s).", game_id)
                    raise HTTPException(424, KEY_REJECTED)
                log.exception("Engine error in game %s", game_id)
                raise HTTPException(502, "The host couldn't answer just now. Please try again.")

            values = self.store.state(game_id)
            game.status = view["status"]
            game.used = view["used"]
            game.hinted = bool(values.get("hinted"))
            if game.status != "playing" and game.finished_at is None:
                game.finished_at = utcnow()
                game.score = score_for(game.status, game.used, game.hinted)
                # Village Adventure: winning the newest map unlocks the next one.
                if game.mode == "village" and game.status == "won" and game.level == user.village_level:
                    user.village_level = min(game.level + 1, VILLAGE_MAPS + 1)
            db.commit()
        return self._out(game, view)
