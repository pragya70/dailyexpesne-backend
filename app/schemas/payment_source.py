from pydantic import BaseModel, Field

from app.models.enums import PaymentSourceType
from app.schemas.common import ORMModel


class PaymentSourceCreate(BaseModel):
    provider: str = Field(min_length=1, max_length=50)
    type: PaymentSourceType = PaymentSourceType.WALLET
    display_name: str = Field(min_length=1, max_length=100)
    account_ref: str | None = Field(default=None, max_length=50)


class PaymentSourceUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    account_ref: str | None = None
    is_active: bool | None = None


class PaymentSourceOut(ORMModel):
    id: int
    provider: str
    type: PaymentSourceType
    display_name: str
    account_ref: str | None
    is_active: bool
