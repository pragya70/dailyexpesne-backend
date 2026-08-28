from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import PaymentSource
from app.models.enums import PaymentSourceType
from app.schemas.payment_source import PaymentSourceCreate, PaymentSourceUpdate

_PROVIDER_TYPE_HINT = {
    "ESEWA": PaymentSourceType.WALLET,
    "KHALTI": PaymentSourceType.WALLET,
    "CONNECTIPS": PaymentSourceType.BANK,
    "BANK": PaymentSourceType.BANK,
    "CARD": PaymentSourceType.CARD,
    "CASH": PaymentSourceType.CASH,
}


def list_payment_sources(db: Session, user_id: int) -> list[PaymentSource]:
    return list(
        db.scalars(
            select(PaymentSource)
            .where(PaymentSource.user_id == user_id)
            .order_by(PaymentSource.provider)
        )
    )


def get_payment_source(db: Session, user_id: int, ps_id: int) -> PaymentSource:
    ps = db.scalar(
        select(PaymentSource).where(
            PaymentSource.id == ps_id, PaymentSource.user_id == user_id
        )
    )
    if not ps:
        raise NotFoundError("Payment source not found")
    return ps


def create_payment_source(
    db: Session, user_id: int, data: PaymentSourceCreate
) -> PaymentSource:
    ps = PaymentSource(user_id=user_id, **data.model_dump())
    ps.provider = ps.provider.upper()
    db.add(ps)
    db.commit()
    db.refresh(ps)
    return ps


def update_payment_source(
    db: Session, user_id: int, ps_id: int, data: PaymentSourceUpdate
) -> PaymentSource:
    ps = get_payment_source(db, user_id, ps_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(ps, field, value)
    db.commit()
    db.refresh(ps)
    return ps


def delete_payment_source(db: Session, user_id: int, ps_id: int) -> None:
    ps = get_payment_source(db, user_id, ps_id)
    db.delete(ps)
    db.commit()


def get_or_create_for_provider(
    db: Session, user_id: int, provider: str
) -> PaymentSource:
    """Used by the detected-transaction flow when the app does not send a
    payment_source_id - resolve (or lazily create) one from the provider slug."""
    provider = (provider or "OTHER").upper()
    ps = db.scalar(
        select(PaymentSource).where(
            PaymentSource.user_id == user_id, PaymentSource.provider == provider
        )
    )
    if ps:
        return ps
    ps = PaymentSource(
        user_id=user_id,
        provider=provider,
        type=_PROVIDER_TYPE_HINT.get(provider, PaymentSourceType.WALLET),
        display_name=provider.title(),
    )
    db.add(ps)
    db.flush()
    return ps
