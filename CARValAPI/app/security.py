"""Passwords, login tokens and "who is asking" for the routes.

- Passwords are hashed with Argon2 (argon2-cffi's defaults, the current recommendation); only the hash is stored.
- A login gives a signed JWT (HS256, 14 days) in an httpOnly cookie: the site's JavaScript can't read it, which keeps a
  script injected into the page from stealing the session. The cookie is SameSite=Lax, so other websites can't make
  the browser send it with a form post (cross-site request forgery).
"""
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import COOKIE_NAME, COOKIE_SECURE, SECRET_KEY, TOKEN_DAYS
from app.db import get_db
from app.models import User

_hasher = PasswordHasher()
# a real hash to check against when the email is unknown, so a wrong email takes as long as a wrong password and
# response times don't reveal which emails have accounts
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(user: User | None, password: str) -> bool:
    try:
        return _hasher.verify(user.password_hash if user else _DUMMY_HASH, password) and user is not None
    except (VerificationError, InvalidHashError):
        return False


def set_login_cookie(response: Response, user: User) -> None:
    now = datetime.now(timezone.utc)
    token = jwt.encode({"sub": str(user.id), "iat": now, "exp": now + timedelta(days=TOKEN_DAYS)}, SECRET_KEY,
                       algorithm="HS256")
    response.set_cookie(COOKIE_NAME, token, max_age=TOKEN_DAYS * 86400, httponly=True, samesite="lax",
                        secure=COOKIE_SECURE, path="/")


def clear_login_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", samesite="lax", secure=COOKIE_SECURE, httponly=True)


def optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    """The logged-in user, or None for visitors (and for expired or tampered tokens)."""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    try:
        user_id = int(jwt.decode(token, SECRET_KEY, algorithms=["HS256"])["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    return db.get(User, user_id)


def current_user(user: User | None = Depends(optional_user)) -> User:
    """For routes that need an account."""
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Please log in")
    return user
