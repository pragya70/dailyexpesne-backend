"""Rule-based auto categorization for V1.

Merchant string -> category name. Deliberately simple and debuggable; an AI
fallback slots in at `categorize()` for V2 without touching callers.
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Category

# substring (lowercased) -> default category name
MERCHANT_RULES: dict[str, str] = {
    "pathao": "Transport",
    "indrive": "Transport",
    "tootle": "Transport",
    "foodmandu": "Food",
    "bhojdeals": "Food",
    "foodlink": "Food",
    "kfc": "Food",
    "daraz": "Shopping",
    "sastodeal": "Shopping",
    "bhatbhateni": "Groceries",
    "bhat-bhateni": "Groceries",
    "salesberry": "Groceries",
    "big mart": "Groceries",
    "ncell": "Mobile",
    "ntc": "Mobile",
    "nepal telecom": "Mobile",
    "worldlink": "Bills",
    "vianet": "Bills",
    "subisu": "Bills",
    "nea": "Bills",
    "khanepani": "Bills",
    "netflix": "Entertainment",
    "spotify": "Entertainment",
    "youtube": "Entertainment",
    "qfx": "Entertainment",
    "petrol": "Fuel",
    "fuel": "Fuel",
    "pump": "Fuel",
    "pharmacy": "Healthcare",
    "hospital": "Healthcare",
    "clinic": "Healthcare",
}


def match_category_name(merchant: str | None) -> str | None:
    if not merchant:
        return None
    m = merchant.lower()
    for needle, category in MERCHANT_RULES.items():
        if needle in m:
            return category
    return None


def categorize(db: Session, user_id: int, merchant: str | None) -> int | None:
    """Return a category_id for the user, or None if no rule matched."""
    name = match_category_name(merchant)
    if not name:
        return None
    return db.scalar(
        select(Category.id).where(
            Category.user_id == user_id,
            func.lower(Category.name) == name.lower(),
        )
    )
