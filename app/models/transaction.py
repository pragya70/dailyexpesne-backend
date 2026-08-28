from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import TransactionSource, TransactionStatus, TransactionType
from app.models.mixins import TimestampMixin


class Transaction(Base, TimestampMixin):
    __tablename__ = "transactions"
    __table_args__ = (
        # Hard idempotency guard for auto-captured transactions.
        UniqueConstraint(
            "user_id", "external_reference", name="uq_transaction_external_reference"
        ),
        Index("ix_transaction_user_date", "user_id", "transaction_date"),
        Index(
            "ix_transaction_dedupe",
            "user_id",
            "amount",
            "provider",
            "transaction_date",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL")
    )
    payment_source_id: Mapped[int | None] = mapped_column(
        ForeignKey("payment_sources.id", ondelete="SET NULL")
    )

    amount: Mapped[float] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(String(3), default="NPR")

    merchant: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str | None] = mapped_column(String(50))

    transaction_type: Mapped[TransactionType] = mapped_column(
        Enum(TransactionType), default=TransactionType.EXPENSE
    )
    status: Mapped[TransactionStatus] = mapped_column(
        Enum(TransactionStatus), default=TransactionStatus.SUCCESS
    )
    source: Mapped[TransactionSource] = mapped_column(
        Enum(TransactionSource), default=TransactionSource.MANUAL
    )

    transaction_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True
    )

    # Provenance for detected transactions.
    external_reference: Mapped[str | None] = mapped_column(String(128))
    raw_message: Mapped[str | None] = mapped_column(Text)
    is_reviewed: Mapped[bool] = mapped_column(default=True)

    user = relationship("User", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")
    payment_source = relationship("PaymentSource", back_populates="transactions")
