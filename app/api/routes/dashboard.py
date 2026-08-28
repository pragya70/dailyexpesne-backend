from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.report import DashboardOut
from app.services import report_service

router = APIRouter()


@router.get("", response_model=DashboardOut)
def dashboard(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return report_service.dashboard(db, user.id)
