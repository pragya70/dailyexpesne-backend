from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.integrations import list_providers
from app.models import User
from app.schemas.payment_source import (
    PaymentSourceCreate,
    PaymentSourceOut,
    PaymentSourceUpdate,
)
from app.services import payment_source_service

router = APIRouter()


@router.get("/providers", response_model=list[str])
def providers():
    return list_providers()


@router.get("", response_model=list[PaymentSourceOut])
def list_sources(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return payment_source_service.list_payment_sources(db, user.id)


@router.post("", response_model=PaymentSourceOut, status_code=status.HTTP_201_CREATED)
def create_source(
    data: PaymentSourceCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return payment_source_service.create_payment_source(db, user.id, data)


@router.put("/{ps_id}", response_model=PaymentSourceOut)
def update_source(
    ps_id: int,
    data: PaymentSourceUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return payment_source_service.update_payment_source(db, user.id, ps_id, data)


@router.delete("/{ps_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(
    ps_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    payment_source_service.delete_payment_source(db, user.id, ps_id)
