"""Accounts: sign up, log in, log out, and "who am I" (the site asks this on load)."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.schemas.account_schema import LoginInput, RegisterInput, UserOut
from app.security import clear_login_cookie, current_user, hash_password, set_login_cookie, verify_password

router = APIRouter(prefix="/auth", tags=["accounts"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterInput, response: Response, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    user = User(email=email, password_hash=hash_password(data.password), display_name=data.display_name.strip())
    db.add(user)
    db.commit()
    set_login_cookie(response, user)  # signed in straight away
    return user


@router.post("/login", response_model=UserOut)
def login(data: LoginInput, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if not verify_password(user, data.password):
        # one message for both cases, so the form doesn't reveal which emails have accounts
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    set_login_cookie(response, user)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    clear_login_cookie(response)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
