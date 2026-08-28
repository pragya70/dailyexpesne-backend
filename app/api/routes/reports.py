from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.report import MonthlyReportOut
from app.services import report_service

router = APIRouter()


@router.get("/monthly", response_model=MonthlyReportOut)
def monthly(
    month: str | None = Query(
        default=None, description="YYYY-MM; defaults to current month"
    ),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if month:
        year, mon = (int(x) for x in month.split("-"))
    else:
        today = date.today()
        year, mon = today.year, today.month
    return report_service.monthly_report(db, user.id, year, mon)
