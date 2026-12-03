import secrets
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api import mailer, security
from api.db import get_db
from api.models import PasswordResetToken, User
from api.schemas import ForgotIn, LoginIn, MessageOut, RegisterIn, ResetIn, UserOut
from api.security import (
    clear_auth_cookie,
    client_ip,
    forgot_limiter,
    hash_password,
    hash_token,
    login_limiter,
    set_auth_cookie,
    utcnow,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

RESET_MINUTES = 30
FORGOT_MESSAGE = "If an account exists for that email, we've sent a password reset link. It expires in 30 minutes."
EMAIL_TAKEN = "That email is already registered."
USERNAME_TAKEN = "That username is taken."


def _constraint(e: IntegrityError) -> str | None:
    """Which unique rule a failed insert broke, on PostgreSQL or SQLite."""
    name = getattr(getattr(e.orig, "diag", None), "constraint_name", None)
    if name:
        return name
    text = str(e.orig)  # SQLite: "UNIQUE constraint failed: users.email" / "...: index 'uq_...'"
    for column, constraint in (
        ("users.in_game_id", "uq_users_in_game_id"),
        ("users.email", "uq_users_email"),
        ("uq_users_username_lower", "uq_users_username_lower"),
    ):
        if column in text:
            return constraint
    return None


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, response: Response, db: Session = Depends(get_db)):
    if db.scalar(select(User.id).where(User.email == body.email)):
        raise HTTPException(409, EMAIL_TAKEN)
    if db.scalar(select(User.id).where(func.lower(User.username) == body.username.lower())):
        raise HTTPException(409, USERNAME_TAKEN)

    password_hash = hash_password(body.password)
    for _ in range(security.ID_ATTEMPTS):
        user = User(
            email=body.email,
            username=body.username,
            in_game_id=security.new_in_game_id(),
            password_hash=password_hash,
        )
        db.add(user)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            name = _constraint(e)
            if name == "uq_users_in_game_id":
                continue  # ID collision: draw a new one
            if name == "uq_users_email":
                raise HTTPException(409, EMAIL_TAKEN)
            if name == "uq_users_username_lower":
                raise HTTPException(409, USERNAME_TAKEN)
            raise
        db.refresh(user)
        set_auth_cookie(response, user)
        return user
    raise HTTPException(503, "Could not create a unique in-game ID. Please try again.")


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    login_limiter.hit(f"{client_ip(request)}|{body.email}")
    user = db.scalar(select(User).where(User.email == body.email))
    if user is None:
        verify_password(body.password, security.dummy_hash())
        raise HTTPException(401, "Invalid email or password.")
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password.")
    set_auth_cookie(response, user)
    return user


@router.post("/logout", response_model=MessageOut)
def logout(response: Response):
    clear_auth_cookie(response)
    return {"message": "Logged out."}


@router.post("/forgot-password", response_model=MessageOut)
def forgot_password(body: ForgotIn, request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
    forgot_limiter.hit(client_ip(request))
    user = db.scalar(select(User).where(User.email == body.email))
    if user is not None:
        now = utcnow()
        # Only the newest link works.
        db.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
            .values(used_at=now)
        )
        token = secrets.token_urlsafe(32)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(token),
                expires_at=now + timedelta(minutes=RESET_MINUTES),
            )
        )
        db.commit()
        # Sent after the response, so the reply time doesn't reveal whether the account exists.
        background.add_task(mailer.send_reset_email, user.email, user.username, mailer.reset_link(token))
    return {"message": FORGOT_MESSAGE}


@router.post("/reset-password", response_model=MessageOut)
def reset_password(body: ResetIn, db: Session = Depends(get_db)):
    now = utcnow()
    row = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(body.token)).with_for_update()
    )
    if row is None or row.used_at is not None or row.expires_at <= now:
        raise HTTPException(400, "This reset link is invalid or has expired. Please request a new one.")
    user = db.get(User, row.user_id)
    user.password_hash = hash_password(body.new_password)
    row.used_at = now
    db.commit()
    return {"message": "Your password has been reset. You can now log in."}
