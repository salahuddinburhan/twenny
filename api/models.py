from datetime import datetime, timezone

from sqlalchemy import (
    DDL,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    event,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from api.db import Base, UTCDateTime


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        UniqueConstraint("in_game_id", name="uq_users_in_game_id"),
        Index("uq_users_username_lower", text("lower(username)"), unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254))  # always stored lowercased
    username: Mapped[str] = mapped_column(String(20))  # unique case-insensitively (index above)
    in_game_id: Mapped[str] = mapped_column(String(9))  # TQ-XXXXXX, immutable (trigger below)
    password_hash: Mapped[str] = mapped_column(String(100))
    # Village Adventure: the highest map unlocked (1..10); 11 means every map is done.
    village_level: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now, server_default=func.now())


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)  # SHA-256 hex; raw token is never stored
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    used_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now, server_default=func.now())


class Game(Base):
    """One row per engine game. The secret lives here (never sent to the client while playing)."""

    __tablename__ = "games"
    __table_args__ = (
        CheckConstraint("status IN ('playing', 'won', 'lost')", name="ck_games_status"),
        CheckConstraint("mode IN ('classic', 'village')", name="ck_games_mode"),
        Index("ix_games_user_status", "user_id", "status"),
        Index("ix_games_finished_at", "finished_at"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)  # = engine game_id (uuid hex)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    secret_id: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(10), default="playing")
    used: Mapped[int] = mapped_column(Integer, default=0)
    hinted: Mapped[bool] = mapped_column(Boolean, default=False)
    score: Mapped[int | None] = mapped_column(Integer)  # null until finished
    mode: Mapped[str] = mapped_column(String(10), default="classic", server_default=text("'classic'"))
    level: Mapped[int | None] = mapped_column(Integer)  # village map number; null for classic games
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


# The in-game ID can never change, even from a manual SQL update (one trigger per database type).
event.listen(
    User.__table__,
    "after_create",
    DDL(
        """
        CREATE OR REPLACE FUNCTION users_in_game_id_immutable() RETURNS trigger AS $$
        BEGIN
          IF NEW.in_game_id IS DISTINCT FROM OLD.in_game_id THEN
            RAISE EXCEPTION 'in_game_id is immutable';
          END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    ).execute_if(dialect="postgresql"),
)
event.listen(
    User.__table__,
    "after_create",
    DDL(
        "CREATE TRIGGER trg_users_in_game_id_immutable BEFORE UPDATE OF in_game_id ON users "
        "FOR EACH ROW EXECUTE FUNCTION users_in_game_id_immutable()"
    ).execute_if(dialect="postgresql"),
)
event.listen(
    User.__table__,
    "after_create",
    DDL(
        "CREATE TRIGGER trg_users_in_game_id_immutable BEFORE UPDATE OF in_game_id ON users "
        "FOR EACH ROW WHEN NEW.in_game_id IS NOT OLD.in_game_id "
        "BEGIN SELECT RAISE(ABORT, 'in_game_id is immutable'); END"
    ).execute_if(dialect="sqlite"),
)
