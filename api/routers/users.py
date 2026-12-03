from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.db import get_db
from api.models import User
from api.schemas import MessageOut, PasswordChangeIn, UserOut, UsernameIn
from api.security import current_user, hash_password, set_auth_cookie, verify_password

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.patch("/username", response_model=UserOut)
def change_username(body: UsernameIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    taken = db.scalar(
        select(User.id).where(func.lower(User.username) == body.username.lower(), User.id != user.id)
    )
    if taken:
        raise HTTPException(409, "That username is taken.")
    user.username = body.username
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That username is taken.")
    return user


@router.post("/password", response_model=MessageOut)
def change_password(
    body: PasswordChangeIn,
    response: Response,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Your current password is incorrect.")
    user.password_hash = hash_password(body.new_password)
    db.commit()
    set_auth_cookie(response, user)  # other sessions are signed out; this one stays logged in
    return {"message": "Password changed."}
