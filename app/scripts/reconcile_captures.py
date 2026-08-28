"""One-off cleanup for auto-captures stored by an older, buggier parser.

Fixes, for NOTIFICATION-sourced transactions the user has not reviewed yet:
  * direction: a message that clearly describes money coming in
    (RECEIVE / received / deposited / credited, with no outgoing verb) that was
    stored as an EXPENSE  ->  INCOME
  * merchant: a bare account number ("A/C:###5511") where we never resolved a
    real counterparty  ->  cleared, and the row re-categorised

Idempotent: running it again is a no-op once everything is clean.

    python -m app.scripts.reconcile_captures          # apply
    python -m app.scripts.reconcile_captures --dry-run # just report
"""
from __future__ import annotations

import argparse
import re

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Transaction
from app.models.enums import TransactionSource, TransactionType
from app.services.categorization import categorize
from app.services.duplicate_detection import _is_account_ish

_CREDIT = re.compile(
    r"\b(receive|received|deposit|deposited|credited|refund)\b", re.IGNORECASE
)
_DEBIT = re.compile(
    r"\b(debited|withdrawn|paid|sent|purchase)\b", re.IGNORECASE
)


def _looks_incoming(raw: str | None) -> bool:
    if not raw:
        return False
    return bool(_CREDIT.search(raw)) and not _DEBIT.search(raw)


def run(dry_run: bool = False) -> None:
    db = SessionLocal()
    flipped = cleared = 0
    try:
        rows = db.scalars(
            select(Transaction).where(
                Transaction.source == TransactionSource.NOTIFICATION,
                Transaction.is_reviewed.is_(False),
            )
        ).all()

        for row in rows:
            changed = False

            if (
                row.transaction_type == TransactionType.EXPENSE
                and _looks_incoming(row.raw_message)
            ):
                print(f"  #{row.id} {row.provider} {row.amount}: EXPENSE -> INCOME")
                if not dry_run:
                    row.transaction_type = TransactionType.INCOME
                flipped += 1
                changed = True

            if _is_account_ish(row.merchant):
                print(f"  #{row.id} {row.provider} {row.amount}: drop merchant "
                      f"{row.merchant!r}")
                if not dry_run:
                    row.merchant = None
                    row.category_id = categorize(db, row.user_id, None)
                cleared += 1
                changed = True

            if changed and not dry_run:
                db.add(row)

        if not dry_run:
            db.commit()
    finally:
        db.close()

    verb = "would fix" if dry_run else "fixed"
    print(f"\n{verb}: {flipped} direction, {cleared} merchant")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    run(**vars(ap.parse_args()))
