from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Budget, Transaction
from app.models.enums import TransactionType
from app.schemas.budget import BudgetCreate, BudgetUpdate


def _month_bounds(year: int, month: int) -> tuple[datetime, datetime]:
    start = datetime(year, month, 1, tzinfo=timezone.utc)
    if month == 12:
        end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        end = datetime(year, month + 1, 1, tzinfo=timezone.utc)
    return start, end


def spent_for(
    db: Session, user_id: int, year: int, month: int, category_id: int | None
) -> float:
    start, end = _month_bounds(year, month)
    filters = [
        Transaction.user_id == user_id,
        Transaction.transaction_type == TransactionType.EXPENSE,
        Transaction.transaction_date >= start,
        Transaction.transaction_date < end,
    ]
    if category_id is not None:
        filters.append(Transaction.category_id == category_id)
    total = db.scalar(select(func.coalesce(func.sum(Transaction.amount), 0)).where(*filters))
    return float(total or 0)


def _progress(db: Session, user_id: int, b: Budget) -> dict:
    spent = spent_for(db, user_id, b.year, b.month, b.category_id)
    amount = float(b.amount)
    return {
        "id": b.id,
        "category_id": b.category_id,
        "amount": amount,
        "currency": b.currency,
        "period": b.period,
        "year": b.year,
        "month": b.month,
        "spent": spent,
        "remaining": amount - spent,
        "percent_used": round(spent / amount * 100, 1) if amount else 0.0,
    }


def list_budgets(db: Session, user_id: int) -> list[dict]:
    rows = db.scalars(
        select(Budget)
        .where(Budget.user_id == user_id)
        .order_by(Budget.year.desc(), Budget.month.desc())
    )
    return [_progress(db, user_id, b) for b in rows]


def get_budget(db: Session, user_id: int, budget_id: int) -> Budget:
    b = db.scalar(
        select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id)
    )
    if not b:
        raise NotFoundError("Budget not found")
    return b


def create_budget(db: Session, user_id: int, data: BudgetCreate) -> dict:
    dup = db.scalar(
        select(Budget).where(
            Budget.user_id == user_id,
            Budget.category_id == data.category_id,
            Budget.year == data.year,
            Budget.month == data.month,
        )
    )
    if dup:
        raise ConflictError("Budget for this category and period already exists")
    b = Budget(user_id=user_id, **data.model_dump())
    db.add(b)
    db.commit()
    db.refresh(b)
    return _progress(db, user_id, b)


def update_budget(
    db: Session, user_id: int, budget_id: int, data: BudgetUpdate
) -> dict:
    b = get_budget(db, user_id, budget_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(b, field, value)
    db.commit()
    db.refresh(b)
    return _progress(db, user_id, b)


def delete_budget(db: Session, user_id: int, budget_id: int) -> None:
    b = get_budget(db, user_id, budget_id)
    db.delete(b)
    db.commit()


def overall_budget_amount(
    db: Session, user_id: int, year: int, month: int
) -> float | None:
    total = db.scalar(
        select(func.sum(Budget.amount)).where(
            Budget.user_id == user_id,
            Budget.year == year,
            Budget.month == month,
        )
    )
    return float(total) if total is not None else None
