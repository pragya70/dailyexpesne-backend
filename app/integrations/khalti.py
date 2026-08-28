"""Khalti connector. See esewa.py for the V1/V2 pattern."""
from app.integrations.notification import NotificationProvider


class KhaltiProvider(NotificationProvider):
    def __init__(self) -> None:
        super().__init__("KHALTI", "Khalti")
