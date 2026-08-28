import enum


class TransactionType(str, enum.Enum):
    EXPENSE = "EXPENSE"
    INCOME = "INCOME"
    REFUND = "REFUND"
    TRANSFER = "TRANSFER"


class TransactionStatus(str, enum.Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"
    CANCELLED = "CANCELLED"


class TransactionSource(str, enum.Enum):
    MANUAL = "MANUAL"
    NOTIFICATION = "NOTIFICATION"
    SMS = "SMS"
    API = "API"
    IMPORT = "IMPORT"


class PaymentSourceType(str, enum.Enum):
    WALLET = "WALLET"
    BANK = "BANK"
    CARD = "CARD"
    CASH = "CASH"


class BudgetPeriod(str, enum.Enum):
    MONTHLY = "MONTHLY"
    WEEKLY = "WEEKLY"
    YEARLY = "YEARLY"


# V1 provider slugs. Plain strings so new providers never require a migration.
PROVIDERS = ["ESEWA", "KHALTI", "BANK", "CONNECTIPS", "CARD", "CASH"]
