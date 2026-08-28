"""Provider lookup. The transaction service asks the registry for a connector
by slug and gets back something implementing `PaymentProvider` - it never
constructs a concrete provider itself.
"""
from __future__ import annotations

from app.integrations.base import PaymentProvider
from app.integrations.connectips import ConnectIPSProvider
from app.integrations.esewa import ESewaProvider
from app.integrations.khalti import KhaltiProvider
from app.integrations.notification import NotificationProvider

_REGISTRY: dict[str, PaymentProvider] = {
    p.slug: p
    for p in (
        ESewaProvider(),
        KhaltiProvider(),
        ConnectIPSProvider(),
        NotificationProvider("BANK", "Bank"),
        NotificationProvider("CARD", "Card"),
        NotificationProvider("CASH", "Cash"),
    )
}


def get_provider(slug: str) -> PaymentProvider:
    key = (slug or "").upper()
    # Unknown providers still work in V1 via the generic connector.
    return _REGISTRY.get(key) or NotificationProvider(key or "OTHER")


def list_providers() -> list[str]:
    return sorted(_REGISTRY)
