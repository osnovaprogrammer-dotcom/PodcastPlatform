import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

from jose import jwt, JWTError
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy.orm import Session

from . import crud, models
from .database import get_db

SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
passwords = PasswordHasher()
bearer = OAuth2PasswordBearer(tokenUrl="/api/token")
DB = Annotated[Session, Depends(get_db)]


def login(db, username, password):
    user = crud.by_name(db, username)
    try:
        if not user:
            raise VerificationError
        passwords.verify(user.password_hash, password)
    except VerificationError:
        raise HTTPException(401, "Неверный логин или пароль")
    expires = datetime.now(timezone.utc) + timedelta(hours=4)
    payload = {"sub": str(user.id), "exp": expires}
    return {"access_token": jwt.encode(payload, SECRET, algorithm="HS256")}


def current_user(db: DB, token: str = Depends(bearer)):
    try:
        payload = jwt.decode(token, SECRET, algorithms=["HS256"], options={"require_exp": True, "require_sub": True})
        user = db.get(models.User, int(payload["sub"]))
    except (JWTError, ValueError):
        user = None
    if not user:
        raise HTTPException(401, "Войдите заново")
    return user


def check_access(allowed):
    if not allowed:
        raise HTTPException(403, "Недостаточно прав")


def author(user=Depends(current_user)):
    check_access(user.role == "author")
    return user


def listener(user=Depends(current_user)):
    check_access(user.role == "listener")
    return user


User = Annotated[models.User, Depends(current_user)]
Author = Annotated[models.User, Depends(author)]
Listener = Annotated[models.User, Depends(listener)]


