"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-08-27
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

txn_type = sa.Enum(
    "EXPENSE", "INCOME", "REFUND", "TRANSFER", name="transactiontype"
)
txn_status = sa.Enum(
    "PENDING", "SUCCESS", "FAILED", "REFUNDED", "CANCELLED", name="transactionstatus"
)
txn_source = sa.Enum(
    "MANUAL", "NOTIFICATION", "SMS", "API", "IMPORT", name="transactionsource"
)
ps_type = sa.Enum("WALLET", "BANK", "CARD", "CASH", name="paymentsourcetype")
budget_period = sa.Enum("MONTHLY", "WEEKLY", "YEARLY", name="budgetperiod")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(255)),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(20)),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_phone", "users", ["phone"], unique=True)

    op.create_table(
        "categories",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("icon", sa.String(50)),
        sa.Column("color", sa.String(20)),
        sa.Column("is_default", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "name", name="uq_category_user_name"),
    )
    op.create_index("ix_categories_user_id", "categories", ["user_id"])

    op.create_table(
        "payment_sources",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("type", ps_type, nullable=False, server_default="WALLET"),
        sa.Column("display_name", sa.String(100), nullable=False),
        sa.Column("account_ref", sa.String(50)),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint(
            "user_id", "provider", "display_name", name="uq_payment_source_user"
        ),
    )
    op.create_index("ix_payment_sources_user_id", "payment_sources", ["user_id"])

    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "category_id",
            sa.Integer,
            sa.ForeignKey("categories.id", ondelete="SET NULL"),
        ),
        sa.Column(
            "payment_source_id",
            sa.Integer,
            sa.ForeignKey("payment_sources.id", ondelete="SET NULL"),
        ),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="NPR"),
        sa.Column("merchant", sa.String(255)),
        sa.Column("description", sa.Text),
        sa.Column("provider", sa.String(50)),
        sa.Column("transaction_type", txn_type, nullable=False, server_default="EXPENSE"),
        sa.Column("status", txn_status, nullable=False, server_default="SUCCESS"),
        sa.Column("source", txn_source, nullable=False, server_default="MANUAL"),
        sa.Column("transaction_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("external_reference", sa.String(128)),
        sa.Column("raw_message", sa.Text),
        sa.Column("is_reviewed", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint(
            "user_id", "external_reference", name="uq_transaction_external_reference"
        ),
    )
    op.create_index("ix_transactions_user_id", "transactions", ["user_id"])
    op.create_index(
        "ix_transaction_user_date", "transactions", ["user_id", "transaction_date"]
    )
    op.create_index(
        "ix_transaction_dedupe",
        "transactions",
        ["user_id", "amount", "provider", "transaction_date"],
    )
    op.create_index(
        "ix_transactions_transaction_date", "transactions", ["transaction_date"]
    )

    op.create_table(
        "budgets",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "category_id",
            sa.Integer,
            sa.ForeignKey("categories.id", ondelete="CASCADE"),
        ),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="NPR"),
        sa.Column("period", budget_period, nullable=False, server_default="MONTHLY"),
        sa.Column("year", sa.SmallInteger, nullable=False),
        sa.Column("month", sa.SmallInteger, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint(
            "user_id", "category_id", "year", "month", name="uq_budget_period"
        ),
    )
    op.create_index("ix_budgets_user_id", "budgets", ["user_id"])


def downgrade() -> None:
    op.drop_table("budgets")
    op.drop_table("transactions")
    op.drop_table("payment_sources")
    op.drop_table("categories")
    op.drop_table("users")
    for enum in (txn_type, txn_status, txn_source, ps_type, budget_period):
        enum.drop(op.get_bind(), checkfirst=True)
