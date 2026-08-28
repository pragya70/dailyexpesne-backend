from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Category
from app.schemas.category import CategoryCreate, CategoryUpdate

DEFAULT_CATEGORIES: list[tuple[str, str]] = [
    ("Food", "utensils"),
    ("Groceries", "shopping-basket"),
    ("Shopping", "shopping-bag"),
    ("Transport", "bus"),
    ("Fuel", "fuel"),
    ("Bills", "receipt"),
    ("Mobile", "smartphone"),
    ("Healthcare", "heart-pulse"),
    ("Entertainment", "clapperboard"),
    ("Education", "graduation-cap"),
    ("Rent", "home"),
    ("Travel", "plane"),
    ("Family", "users"),
    ("Other", "circle-dot"),
]


def seed_default_categories(db: Session, user_id: int) -> None:
    for name, icon in DEFAULT_CATEGORIES:
        db.add(Category(user_id=user_id, name=name, icon=icon, is_default=True))


def list_categories(db: Session, user_id: int) -> list[Category]:
    return list(
        db.scalars(
            select(Category)
            .where(Category.user_id == user_id)
            .order_by(Category.name)
        )
    )


def get_category(db: Session, user_id: int, category_id: int) -> Category:
    cat = db.scalar(
        select(Category).where(
            Category.id == category_id, Category.user_id == user_id
        )
    )
    if not cat:
        raise NotFoundError("Category not found")
    return cat


def create_category(db: Session, user_id: int, data: CategoryCreate) -> Category:
    dup = db.scalar(
        select(Category).where(
            Category.user_id == user_id, Category.name == data.name
        )
    )
    if dup:
        raise ConflictError("Category with this name already exists")
    cat = Category(user_id=user_id, **data.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


def update_category(
    db: Session, user_id: int, category_id: int, data: CategoryUpdate
) -> Category:
    cat = get_category(db, user_id, category_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(cat, field, value)
    db.commit()
    db.refresh(cat)
    return cat


def delete_category(db: Session, user_id: int, category_id: int) -> None:
    cat = get_category(db, user_id, category_id)
    db.delete(cat)
    db.commit()
