import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")


def _username(v: str) -> str:
    v = v.strip()
    if not USERNAME_RE.fullmatch(v):
        raise ValueError("Username must be 3–20 characters: letters, numbers or underscore.")
    return v


def _password(v: str) -> str:
    if len(v) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if len(v.encode()) > 72:
        raise ValueError("Password is too long (max 72 bytes).")
    return v


Email = Annotated[EmailStr, AfterValidator(lambda v: v.strip().lower())]
Username = Annotated[str, AfterValidator(_username)]
NewPassword = Annotated[str, AfterValidator(_password)]
AnyPassword = Annotated[str, Field(min_length=1, max_length=200)]


class RegisterIn(BaseModel):
    email: Email
    username: Username
    password: NewPassword


class LoginIn(BaseModel):
    email: Email
    password: AnyPassword


class ForgotIn(BaseModel):
    email: Email


class ResetIn(BaseModel):
    token: Annotated[str, Field(min_length=10, max_length=200)]
    new_password: NewPassword


class UsernameIn(BaseModel):
    username: Username


class PasswordChangeIn(BaseModel):
    current_password: AnyPassword
    new_password: NewPassword


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    email: str
    username: str
    in_game_id: str
    created_at: datetime
    village_level: int = 1


class MessageOut(BaseModel):
    message: str


# ---------- games ----------
class HistoryLine(BaseModel):
    who: str  # "you" or "host"
    text: str


class GameOut(BaseModel):
    """Exactly what Store.view() returns, plus the score (null until finished)."""

    id: str
    category: str
    history: list[HistoryLine]
    used: int
    max: int
    status: Literal["playing", "won", "lost"]
    hint_ready: bool
    answer: str | None  # only set by the engine once the game is finished
    score: int | None
    mode: Literal["classic", "village"] = "classic"
    level: int | None = None  # village map number


class NewGameIn(BaseModel):
    mode: Literal["classic", "village"] = "classic"
    level: int | None = Field(default=None, ge=1, le=10)


class VillageOut(BaseModel):
    unlocked: int  # highest map the player may enter (1..10)
    completed: bool  # all 10 maps won
    maps: int
    active: dict[int, str]  # map number -> id of the game in progress there


class TurnIn(BaseModel):
    action: Literal["ask", "guess", "hint"]
    text: Annotated[str | None, Field(max_length=1000)] = None


# ---------- leaderboard ----------
class LeaderboardEntry(BaseModel):
    rank: int
    username: str
    in_game_id: str
    total_score: int
    wins: int
    games: int
    is_me: bool


class LeaderboardOut(BaseModel):
    period: Literal["daily", "weekly", "all"]
    since: datetime | None  # UTC start of the period; null for all-time
    timezone: str
    entries: list[LeaderboardEntry]
    me: LeaderboardEntry | None  # the caller's row, even if outside the top `limit`


# ---------- stats ----------
class GameResult(BaseModel):
    game_id: str
    status: Literal["won", "lost"]
    score: int
    used: int
    hinted: bool
    category: str
    answer: str
    finished_at: datetime


class CategoryStat(BaseModel):
    category: str
    played: int
    wins: int


class StatsOut(BaseModel):
    games_played: int
    wins: int
    losses: int
    win_rate: float  # 0..1
    avg_turns_per_win: float | None
    best_score: int | None
    total_score: int
    current_win_streak: int
    best_win_streak: int
    hint_usage_rate: float  # 0..1
    last_10: list[GameResult]  # newest first
    wins_by_category: list[CategoryStat]
