"""Provider-integration boundary.

The core transaction service never imports a concrete provider. It only ever
receives a `NormalizedTransaction`. Adding eSewa/Khalti/bank official APIs later
means adding a `PaymentProvider` subclass here - the transaction service,
models, and API do not change.
"""
from __future__ import annotations

import abc
from dataclasses import dataclass
from datetime import datetime

from app.models.enums import TransactionStatus, TransactionType


@dataclass(slots=True)
class NormalizedTransaction:
    """The single shape the core system accepts, regardless of origin."""

    amount: float
    currency: str
    provider: str
    merchant: str | None
    status: TransactionStatus
    transaction_type: TransactionType
    transaction_date: datetime
    external_reference: str | None = None
    raw_message: str | None = None


class PaymentProvider(abc.ABC):
    """Common interface for every payment source connector.

    V1 connectors only implement `parse_notification` (turn a phone-detected
    string/dict into a NormalizedTransaction). V2 connectors additionally
    implement `fetch_transactions` against an official API. Neither path
    touches the transaction service internals.
    """

    slug: str
    display_name: str

    @abc.abstractmethod
    def parse_notification(self, payload: dict) -> NormalizedTransaction:
        """Normalize a detected-payment payload from the mobile app."""

    def fetch_transactions(
        self, *, since: datetime, credentials: dict
    ) -> list[NormalizedTransaction]:
        """Official-API pull. Not available in V1."""
        raise NotImplementedError(f"{self.slug} has no official integration yet")

    def supports_official_api(self) -> bool:
        return False
