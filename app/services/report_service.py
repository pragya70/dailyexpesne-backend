from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Category, Transaction
from app.models.enums import TransactionType
from app.schemas.report import (
    CategoryAmount,
    DashboardOut,
    DayAmount,
    MonthlyReportOut,
    ProviderAmount,
)
from app.services.budget_service import _month_bounds, overall_budget_amount


def _sum_expense(db: Session, user_id: int, start, end) -> float:
    total = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
    )
    return float(total or 0)


def _sum_by_type(db: Session, user_id: int, start, end, ttype) -> float:
    total = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == ttype,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
    )
    return float(total or 0)


def _category_breakdown(db: Session, user_id: int, start, end) -> list[CategoryAmount]:
    rows = db.execute(
        select(
            Transaction.category_id,
            func.coalesce(Category.name, "Uncategorized"),
            func.sum(Transaction.amount),
        )
        .join(Category, Category.id == Transaction.category_id, isouter=True)
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
        .group_by(Transaction.category_id, Category.name)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    return [
        CategoryAmount(category_id=cid, category=name, amount=float(amt or 0))
        for cid, name, amt in rows
    ]


def dashboard(db: Session, user_id: int, ref: datetime | None = None) -> DashboardOut:
    ref = ref or datetime.now(timezone.utc)
    start, end = _month_bounds(ref.year, ref.month)
    day_start = datetime(ref.year, ref.month, ref.day, tzinfo=timezone.utc)
    day_end = datetime(ref.year, ref.month, ref.day, 23, 59, 59, tzinfo=timezone.utc)

    total_expense = _sum_expense(db, user_id, start, end)
    budget = overall_budget_amount(db, user_id, ref.year, ref.month)
    top = _category_breakdown(db, user_id, start, end)[:5]

    return DashboardOut(
        month=f"{ref.year:04d}-{ref.month:02d}",
        total_expense=total_expense,
        today_expense=_sum_expense(db, user_id, day_start, day_end),
        total_income=_sum_by_type(db, user_id, start, end, TransactionType.INCOME),
        budget=budget,
        remaining_budget=(budget - total_expense) if budget is not None else None,
        top_categories=top,
    )


def monthly_report(db: Session, user_id: int, year: int, month: int) -> MonthlyReportOut:
    start, end = _month_bounds(year, month)

    total_expense = _sum_by_type(db, user_id, start, end, TransactionType.EXPENSE)
    total_income = _sum_by_type(db, user_id, start, end, TransactionType.INCOME)

    daily_rows = db.execute(
        select(
            func.date(Transaction.transaction_date),
            func.sum(Transaction.amount),
        )
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
        .group_by(func.date(Transaction.transaction_date))
        .order_by(func.date(Transaction.transaction_date))
    ).all()

    provider_rows = db.execute(
        select(
            func.coalesce(Transaction.provider, "UNKNOWN"),
            func.sum(Transaction.amount),
        )
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
        .group_by(Transaction.provider)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()

    return MonthlyReportOut(
        month=f"{year:04d}-{month:02d}",
        total_expense=total_expense,
        total_income=total_income,
        net=total_income - total_expense,
        category_breakdown=_category_breakdown(db, user_id, start, end),
        daily_breakdown=[
            DayAmount(day=str(d), amount=float(a or 0)) for d, a in daily_rows
        ],
        payment_source_breakdown=[
            ProviderAmount(provider=p, amount=float(a or 0)) for p, a in provider_rows
        ],
    )
