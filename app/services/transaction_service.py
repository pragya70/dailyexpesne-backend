"""Core transaction service.

Knows nothing about eSewa/Khalti/banks. Manual entries and detected payments
both converge here; detected payments arrive already normalized by an
integration connector.
"""
from __future__ import annotations

from datetime import datetime, timezone
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.integrations import get_provider
from app.integrations.base import NormalizedTransaction
from app.models import Transaction
from app.models.enums import TransactionSource
from app.schemas.transaction import (
    DetectedTransactionIn,
    TransactionCreate,
    TransactionUpdate,
)
from app.services import payment_source_service
from app.services.categorization import categorize
from app.services.duplicate_detection import find_duplicate, find_reconcilable


def _owned(db: Session, user_id: int, txn_id: int) -> Transaction:
    txn = db.scalar(
        select(Transaction).where(
            Transaction.id == txn_id, Transaction.user_id == user_id
        )
    )
    if not txn:
        raise NotFoundError("Transaction not found")
    return txn


def list_transactions(
    db: Session,
    user_id: int,
    *,
    page: int = 1,
    limit: int = 20,
    category_id: int | None = None,
    provider: str | None = None,
    txn_type: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> tuple[list[Transaction], int]:
    filters = [Transaction.user_id == user_id]
    if category_id is not None:
        filters.append(Transaction.category_id == category_id)
    if provider:
        filters.append(Transaction.provider == provider.upper())
    if txn_type:
        filters.append(Transaction.transaction_type == txn_type)
    if start_date:
        filters.append(Transaction.transaction_date >= start_date)
    if end_date:
        filters.append(Transaction.transaction_date <= end_date)

    total = db.scalar(
        select(func.count()).select_from(Transaction).where(*filters)
    )
    rows = list(
        db.scalars(
            select(Transaction)
            .where(*filters)
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
    )
    return rows, int(total or 0)


def get_transaction(db: Session, user_id: int, txn_id: int) -> Transaction:
    return _owned(db, user_id, txn_id)


def create_manual(
    db: Session, user_id: int, data: TransactionCreate
) -> Transaction:
    payload = data.model_dump()
    if payload.get("category_id") is None:
        payload["category_id"] = categorize(db, user_id, payload.get("merchant"))

    txn = Transaction(
        user_id=user_id,
        source=TransactionSource.MANUAL,
        is_reviewed=True,
        **payload,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def update_transaction(
    db: Session, user_id: int, txn_id: int, data: TransactionUpdate
) -> Transaction:
    txn = _owned(db, user_id, txn_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(txn, field, value)
    db.commit()
    db.refresh(txn)
    return txn


def delete_transaction(db: Session, user_id: int, txn_id: int) -> None:
    txn = _owned(db, user_id, txn_id)
    db.delete(txn)
    db.commit()


def ingest_detected(
    db: Session, user_id: int, data: DetectedTransactionIn
) -> tuple[Transaction, bool]:
    """Validate -> normalize via connector -> dedupe -> categorize -> store.

    Returns (transaction, is_duplicate). On duplicate, the existing row is
    returned unchanged.
    """
    provider = get_provider(data.provider)
    normalized: NormalizedTransaction = provider.parse_notification(
        data.model_dump(mode="json")
    )

    existing = find_duplicate(db, user_id, normalized)
    if existing:
        return existing, True

    stale = find_reconcilable(db, user_id, normalized)
    if stale is not None:
        stale.transaction_type = normalized.transaction_type
        stale.merchant = normalized.merchant
        stale.transaction_date = normalized.transaction_date
        stale.status = normalized.status
        stale.raw_message = normalized.raw_message
        stale.category_id = categorize(db, user_id, normalized.merchant)
        db.commit()
        db.refresh(stale)
        return stale, False

    ps = payment_source_service.get_or_create_for_provider(
        db, user_id, normalized.provider
    )
    category_id = categorize(db, user_id, normalized.merchant)

    txn = Transaction(
        user_id=user_id,
        payment_source_id=ps.id,
        category_id=category_id,
        amount=normalized.amount,
        currency=normalized.currency,
        merchant=normalized.merchant,
        provider=normalized.provider,
        transaction_type=normalized.transaction_type,
        status=normalized.status,
        source=data.source,
        transaction_date=normalized.transaction_date,
        external_reference=normalized.external_reference,
        raw_message=normalized.raw_message,
        is_reviewed=False,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn, False


def pages(total: int, limit: int) -> int:
    return max(1, ceil(total / limit)) if total else 1


def _now() -> datetime:
    return datetime.now(timezone.utc)
