"""Duplicate detection for detected (auto-captured) transactions.

Two-tier check:
  1. Strong: same (user, external_reference) -> definite duplicate.
  2. Heuristic: same user + provider + amount + (merchant) within a short time
     window -> treat as duplicate (the phone delivered the same alert twice).

Plus reconciliation: an existing *unreviewed* auto-capture whose stored parse
now looks wrong (opposite direction, or a bare account number where the merchant
should be) is returned by `find_reconcilable` so the caller can correct it in
place instead of leaving the bad row or adding a second one.
"""
from __future__ import annotations

import re
from datetime import timedelta

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.base import NormalizedTransaction
from app.models import Transaction
from app.models.enums import TransactionSource

# "A/C:###5511", "A/c 12345678", "AC-4192" - a counterparty we failed to name.
_ACCOUNT_ISH = re.compile(r"^\s*a/?c\b[\s:.#*x-]*\d[\d\s#*x-]*$", re.IGNORECASE)


def _is_account_ish(value: str | None) -> bool:
    return bool(value) and bool(_ACCOUNT_ISH.match(value))


def find_duplicate(
    db: Session, user_id: int, txn: NormalizedTransaction
) -> Transaction | None:
    if txn.external_reference:
        strong = db.scalar(
            select(Transaction).where(
                Transaction.user_id == user_id,
                Transaction.external_reference == txn.external_reference,
            )
        )
        if strong:
            return strong

    window = timedelta(seconds=settings.DUPLICATE_WINDOW_SECONDS)
    conditions = [
        Transaction.user_id == user_id,
        Transaction.provider == txn.provider,
        Transaction.amount == txn.amount,
        Transaction.transaction_date >= txn.transaction_date - window,
        Transaction.transaction_date <= txn.transaction_date + window,
    ]
    if txn.merchant:
        conditions.append(Transaction.merchant == txn.merchant)

    return db.scalar(select(Transaction).where(and_(*conditions)))


def find_reconcilable(
    db: Session, user_id: int, txn: NormalizedTransaction
) -> Transaction | None:
    """An existing unreviewed auto-capture that this re-detection should *fix*
    rather than duplicate: same user + provider + amount within the (wide)
    reconcile window, still unreviewed, still notification-sourced, and wrong
    in a way this parse corrects - opposite direction, or an account-number
    "merchant". Returns None when nothing needs fixing.
    """
    if txn.external_reference:
        return None  # strong-keyed rows are already handled by find_duplicate

    window = timedelta(seconds=settings.RECONCILE_WINDOW_SECONDS)
    candidate = db.scalar(
        select(Transaction)
        .where(
            Transaction.user_id == user_id,
            Transaction.provider == txn.provider,
            Transaction.amount == txn.amount,
            Transaction.source == TransactionSource.NOTIFICATION,
            Transaction.is_reviewed.is_(False),
            Transaction.transaction_date >= txn.transaction_date - window,
            Transaction.transaction_date <= txn.transaction_date + window,
        )
        .order_by(Transaction.transaction_date.desc())
    )
    if candidate is None:
        return None

    needs_fix = (
        candidate.transaction_type != txn.transaction_type
        or _is_account_ish(candidate.merchant)
    )
    return candidate if needs_fix else None
