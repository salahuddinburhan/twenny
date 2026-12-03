import hashlib
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from api.config import get_settings
from api.db import get_db
from api.models import User

COOKIE_NAME = "tq_session"
TOKEN_DAYS = 7
ALGORITHM = "HS256"
ID_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I
ID_ATTEMPTS = 5


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------- passwords ----------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


@lru_cache
def dummy_hash() -> str:
    """Checked against when the email is unknown, so login takes the same time either way."""
    return hash_password("timing-equaliser-not-a-password")


# ---------- ids and tokens ----------
def new_in_game_id() -> str:
    return "TQ-" + "".join(secrets.choice(ID_ALPHABET) for _ in range(6))


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _password_version(user: User) -> str:
    # Changes whenever the password changes, so old sessions stop working after a reset.
    return hashlib.sha256(user.password_hash.encode()).hexdigest()[:16]


def create_access_token(user: User) -> str:
    now = utcnow()
    payload = {"sub": str(user.id), "pv": _password_version(user), "iat": now, "exp": now + timedelta(days=TOKEN_DAYS)}
    return jwt.encode(payload, get_settings().jwt_secret, algorithm=ALGORITHM)


def set_auth_cookie(response: Response, user: User) -> None:
    response.set_cookie(
        COOKIE_NAME,
        create_access_token(user),
        max_age=TOKEN_DAYS * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, samesite="lax", secure=get_settings().cookie_secure)


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(401, "Not logged in.")
    try:
        payload = jwt.decode(token, get_settings().jwt_secret, algorithms=[ALGORITHM])
        user = db.get(User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        user = None
        payload = {}
    if user is None or payload.get("pv") != _password_version(user):
        raise HTTPException(401, "Your session has expired. Please log in again.")
    return user


# ---------- rate limiting (in-memory, per process) ----------
class RateLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window = window_seconds
        self.hits: dict[str, deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def hit(self, key: str) -> None:
        now = time.monotonic()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                raise HTTPException(429, "Too many attempts. Please wait a few minutes and try again.")
            q.append(now)

    def reset(self) -> None:
        with self.lock:
            self.hits.clear()


login_limiter = RateLimiter(limit=10, window_seconds=5 * 60)  # per IP + email
forgot_limiter = RateLimiter(limit=5, window_seconds=15 * 60)  # per IP


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
