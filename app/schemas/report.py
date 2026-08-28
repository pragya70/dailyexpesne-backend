from pydantic import BaseModel


class CategoryAmount(BaseModel):
    category_id: int | None
    category: str
    amount: float


class DayAmount(BaseModel):
    day: str  # ISO date
    amount: float


class ProviderAmount(BaseModel):
    provider: str
    amount: float


class DashboardOut(BaseModel):
    month: str
    total_expense: float
    today_expense: float
    total_income: float
    budget: float | None
    remaining_budget: float | None
    top_categories: list[CategoryAmount]


class MonthlyReportOut(BaseModel):
    month: str
    total_expense: float
    total_income: float
    net: float
    category_breakdown: list[CategoryAmount]
    daily_breakdown: list[DayAmount]
    payment_source_breakdown: list[ProviderAmount]
