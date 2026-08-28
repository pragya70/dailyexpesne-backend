from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import TransactionSource, TransactionStatus, TransactionType
from app.schemas.common import ORMModel


class TransactionBase(BaseModel):
    amount: float = Field(gt=0)
    currency: str = Field(default="NPR", min_length=3, max_length=3)
    merchant: str | None = None
    description: str | None = None
    category_id: int | None = None
    payment_source_id: int | None = None
    transaction_type: TransactionType = TransactionType.EXPENSE
    transaction_date: datetime


class TransactionCreate(TransactionBase):
    """Manual entry. source is forced to MANUAL server-side."""


class TransactionUpdate(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    merchant: str | None = None
    description: str | None = None
    category_id: int | None = None
    payment_source_id: int | None = None
    transaction_type: TransactionType | None = None
    status: TransactionStatus | None = None
    transaction_date: datetime | None = None
    is_reviewed: bool | None = None


class DetectedTransactionIn(BaseModel):
    """Payload the Flutter app sends from a parsed notification / SMS."""

    amount: float = Field(gt=0)
    currency: str = Field(default="NPR", min_length=3, max_length=3)
    merchant: str | None = None
    provider: str = Field(min_length=1, max_length=50)
    status: TransactionStatus = TransactionStatus.SUCCESS
    source: TransactionSource = TransactionSource.NOTIFICATION
    transaction_type: TransactionType = TransactionType.EXPENSE
    transaction_date: datetime
    external_reference: str | None = Field(default=None, max_length=128)
    raw_message: str | None = None


class TransactionOut(ORMModel):
    id: int
    amount: float
    currency: str
    merchant: str | None
    description: str | None
    provider: str | None
    category_id: int | None
    payment_source_id: int | None
    transaction_type: TransactionType
    status: TransactionStatus
    source: TransactionSource
    transaction_date: datetime
    external_reference: str | None
    is_reviewed: bool
    created_at: datetime


class TransactionPage(BaseModel):
    total: int
    page: int
    limit: int
    items: list[TransactionOut]


class DetectedTransactionResult(BaseModel):
    duplicate: bool
    transaction: TransactionOut
