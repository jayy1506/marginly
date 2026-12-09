"""Add payment reconciliation columns and payment_transactions ledger table.

Revision ID: 004_payment_ledger
Revises: 003_growth_engine_crm
Create Date: 2026-12-09
"""
from alembic import op
import sqlalchemy as sa


revision = "004_payment_ledger"
down_revision = "003_growth_engine_crm"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("payments") as batch_op:
        batch_op.add_column(sa.Column("expected_amount", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("received_amount", sa.Integer(), nullable=False, server_default="0"))
        batch_op.add_column(sa.Column("bank_reference", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("transaction_date", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("reconciliation_notes", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("verified_by", sa.String(length=255), nullable=True))

    op.create_table(
        "payment_transactions",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("payment_id", sa.Integer(), sa.ForeignKey("payments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.Integer(), sa.ForeignKey("requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("utr", sa.String(length=12), nullable=False),
        sa.Column("claimed_amount", sa.Integer(), nullable=False),
        sa.Column("received_amount", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("payment_date", sa.String(length=32), nullable=True),
        sa.Column("screenshot_path", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="submitted"),
        sa.Column("bank_reference", sa.String(length=100), nullable=True),
        sa.Column("transaction_date", sa.String(length=32), nullable=True),
        sa.Column("reconciliation_notes", sa.Text(), nullable=True),
        sa.Column("verified_by", sa.String(length=255), nullable=True),
        sa.Column("verified_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_payment_transactions_payment_id", "payment_transactions", ["payment_id"])
    op.create_index("ix_payment_transactions_request_id", "payment_transactions", ["request_id"])
    op.create_index("ix_payment_transactions_utr", "payment_transactions", ["utr"])
    op.create_index("ix_payment_transactions_status", "payment_transactions", ["status"])


def downgrade() -> None:
    op.drop_index("ix_payment_transactions_status", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_utr", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_request_id", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_payment_id", table_name="payment_transactions")
    op.drop_table("payment_transactions")

    with op.batch_alter_table("payments") as batch_op:
        batch_op.drop_column("verified_by")
        batch_op.drop_column("reconciliation_notes")
        batch_op.drop_column("transaction_date")
        batch_op.drop_column("bank_reference")
        batch_op.drop_column("received_amount")
        batch_op.drop_column("expected_amount")
