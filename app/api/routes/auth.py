from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import AuthError
from app.core.security import decode_token
from app.models import User
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
)
from app.services import auth_service

router = APIRouter()


@router.post("/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)) -> TokenPair:
    _, tokens = auth_service.register(db, data)
    return tokens


@router.post("/login", response_model=TokenPair)
def login(data: LoginRequest, db: Session = Depends(get_db)) -> TokenPair:
    _, tokens = auth_service.login(db, data.email, data.password)
    return tokens


@router.post("/refresh", response_model=TokenPair)
def refresh(data: RefreshRequest, db: Session = Depends(get_db)) -> TokenPair:
    user_id = decode_token(data.refresh_token, expected_type="refresh")
    if not user_id:
        raise AuthError("Invalid refresh token")
    return auth_service.refresh(db, user_id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(_: User = Depends(get_current_user)) -> None:
    # Stateless JWT: the client discards its tokens. A token denylist in Redis
    # is the V2 upgrade path.
    return None
