"""Generic connector used for every V1 provider.

The mobile app has already parsed the SMS/notification into structured fields,
so V1 just validates and normalizes. `raw_message` is kept so a smarter parser
(or an official API backfill) can re-process it in V2.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.integrations.base import NormalizedTransaction, PaymentProvider
from app.models.enums import TransactionStatus, TransactionType


class NotificationProvider(PaymentProvider):
    def __init__(self, slug: str, display_name: str | None = None) -> None:
        self.slug = slug.upper()
        self.display_name = display_name or slug.title()

    def parse_notification(self, payload: dict) -> NormalizedTransaction:
        amount = float(payload["amount"])
        if amount <= 0:
            raise ValueError("amount must be positive")

        txn_date = payload.get("transaction_date")
        if isinstance(txn_date, str):
            txn_date = datetime.fromisoformat(txn_date)
        if txn_date is None:
            txn_date = datetime.now(timezone.utc)

        return NormalizedTransaction(
            amount=amount,
            currency=payload.get("currency", "NPR"),
            provider=self.slug,
            merchant=payload.get("merchant"),
            status=TransactionStatus(payload.get("status", "SUCCESS")),
            transaction_type=TransactionType(
                payload.get("transaction_type", "EXPENSE")
            ),
            transaction_date=txn_date,
            external_reference=payload.get("external_reference"),
            raw_message=payload.get("raw_message"),
        )
