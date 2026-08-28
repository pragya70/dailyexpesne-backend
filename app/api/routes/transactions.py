from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.transaction import (
    DetectedTransactionIn,
    DetectedTransactionResult,
    TransactionCreate,
    TransactionOut,
    TransactionPage,
    TransactionUpdate,
)
from app.services import transaction_service

router = APIRouter()


@router.get("", response_model=TransactionPage)
def list_transactions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    category_id: int | None = None,
    provider: str | None = None,
    transaction_type: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    rows, total = transaction_service.list_transactions(
        db,
        user.id,
        page=page,
        limit=limit,
        category_id=category_id,
        provider=provider,
        txn_type=transaction_type,
        start_date=start_date,
        end_date=end_date,
    )
    return TransactionPage(total=total, page=page, limit=limit, items=rows)


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return transaction_service.create_manual(db, user.id, data)


@router.post("/detected", response_model=DetectedTransactionResult)
def create_detected(
    data: DetectedTransactionIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Auto-captured payment from the Flutter app (notification / SMS).

    Idempotent: replaying the same payload returns the existing transaction
    with ``duplicate=true`` instead of creating another row.
    """
    txn, is_dup = transaction_service.ingest_detected(db, user.id, data)
    return DetectedTransactionResult(duplicate=is_dup, transaction=txn)


@router.get("/{txn_id}", response_model=TransactionOut)
def get_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return transaction_service.get_transaction(db, user.id, txn_id)


@router.put("/{txn_id}", response_model=TransactionOut)
def update_transaction(
    txn_id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return transaction_service.update_transaction(db, user.id, txn_id, data)


@router.delete("/{txn_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    transaction_service.delete_transaction(db, user.id, txn_id)
