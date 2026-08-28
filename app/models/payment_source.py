from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import PaymentSourceType
from app.models.mixins import TimestampMixin


class PaymentSource(Base, TimestampMixin):
    __tablename__ = "payment_sources"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "provider", "display_name", name="uq_payment_source_user"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str] = mapped_column(String(50))  # ESEWA, KHALTI, NMB, VISA...
    type: Mapped[PaymentSourceType] = mapped_column(
        Enum(PaymentSourceType), default=PaymentSourceType.WALLET
    )
    display_name: Mapped[str] = mapped_column(String(100))
    # Non-sensitive identifier only, e.g. masked tail "****1234".
    account_ref: Mapped[str | None] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(default=True)

    user = relationship("User", back_populates="payment_sources")
    transactions = relationship("Transaction", back_populates="payment_source")
