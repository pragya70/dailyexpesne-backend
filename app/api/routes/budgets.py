from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.budget import BudgetCreate, BudgetProgress, BudgetUpdate
from app.services import budget_service

router = APIRouter()


@router.get("", response_model=list[BudgetProgress])
def list_budgets(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return budget_service.list_budgets(db, user.id)


@router.post("", response_model=BudgetProgress, status_code=status.HTTP_201_CREATED)
def create_budget(
    data: BudgetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return budget_service.create_budget(db, user.id, data)


@router.put("/{budget_id}", response_model=BudgetProgress)
def update_budget(
    budget_id: int,
    data: BudgetUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return budget_service.update_budget(db, user.id, budget_id, data)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    budget_service.delete_budget(db, user.id, budget_id)
