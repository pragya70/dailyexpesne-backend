from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.models.enums import BudgetPeriod
from app.schemas.common import ORMModel


class BudgetCreate(BaseModel):
    category_id: int | None = None
    amount: float = Field(gt=0)
    currency: str = Field(default="NPR", min_length=3, max_length=3)
    period: BudgetPeriod = BudgetPeriod.MONTHLY
    year: int | None = Field(default=None, ge=2000, le=2100)
    month: int | None = Field(default=None, ge=1, le=12)

    @model_validator(mode="after")
    def default_period(self):
        today = date.today()
        if self.year is None:
            self.year = today.year
        if self.month is None:
            self.month = today.month
        return self


class BudgetUpdate(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    period: BudgetPeriod | None = None


class BudgetOut(ORMModel):
    id: int
    category_id: int | None
    amount: float
    currency: str
    period: BudgetPeriod
    year: int
    month: int


class BudgetProgress(BudgetOut):
    spent: float
    remaining: float
    percent_used: float
