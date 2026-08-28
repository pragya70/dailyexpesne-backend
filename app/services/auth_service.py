from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthError, ConflictError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.models import User
from app.schemas.auth import RegisterRequest, TokenPair
from app.services.category_service import seed_default_categories


def _tokens(user: User) -> TokenPair:
    return TokenPair(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


def register(db: Session, data: RegisterRequest) -> tuple[User, TokenPair]:
    exists = db.scalar(select(User).where(User.email == data.email))
    if exists:
        raise ConflictError("Email already registered")

    user = User(
        email=data.email,
        name=data.name,
        phone=data.phone,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    db.flush()
    seed_default_categories(db, user.id)
    db.commit()
    db.refresh(user)
    return user, _tokens(user)


def login(db: Session, email: str, password: str) -> tuple[User, TokenPair]:
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(password, user.password_hash):
        raise AuthError("Incorrect email or password")
    if not user.is_active:
        raise AuthError("User is disabled")
    return user, _tokens(user)


def refresh(db: Session, user_id: str) -> TokenPair:
    user = db.get(User, int(user_id))
    if not user or not user.is_active:
        raise AuthError()
    return _tokens(user)
