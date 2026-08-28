"""eSewa connector.

V1: behaves exactly like the generic notification connector.
V2: implement `fetch_transactions` against the official eSewa API and flip
`supports_official_api`. Nothing else in the backend changes.
"""
from app.integrations.notification import NotificationProvider


class ESewaProvider(NotificationProvider):
    def __init__(self) -> None:
        super().__init__("ESEWA", "eSewa")

    # def fetch_transactions(self, *, since, credentials):  # V2
    #     ...
