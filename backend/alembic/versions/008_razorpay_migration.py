"""Migrate payments to Razorpay schema, classify legacy records, add webhook events

Revision ID: 008_razorpay_migration
Revises: 007_multi_file_upload
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "008_razorpay_migration"
down_revision = "007_multi_file_upload"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("payments") as batch_op:
        batch_op.add_column(sa.Column("payment_provider", sa.String(length=32), nullable=False, server_default="razorpay"))
        batch_op.add_column(sa.Column("is_legacy", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("razorpay_order_id", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("razorpay_payment_id", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("expected_amount_paise", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("captured_amount_paise", sa.Integer(), nullable=False, server_default="0"))
        batch_op.add_column(sa.Column("currency", sa.String(length=10), nullable=False, server_default="INR"))
        batch_op.add_column(sa.Column("payment_environment", sa.String(length=16), nullable=False, server_default="test"))
        batch_op.add_column(sa.Column("payment_method", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("gateway_fee_paise", sa.Integer(), nullable=False, server_default="0"))
        batch_op.add_column(sa.Column("gateway_tax_paise", sa.Integer(), nullable=False, server_default="0"))
        batch_op.add_column(sa.Column("refund_amount_paise", sa.Integer(), nullable=False, server_default="0"))
        batch_op.add_column(sa.Column("receipt_number", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("captured_at", sa.DateTime(), nullable=True))

    op.create_index("ix_payments_payment_provider", "payments", ["payment_provider"])
    op.create_index("ix_payments_razorpay_order_id", "payments", ["razorpay_order_id"], unique=True)
    op.create_index("ix_payments_razorpay_payment_id", "payments", ["razorpay_payment_id"], unique=True)
    op.create_index("ix_payments_payment_environment", "payments", ["payment_environment"])
    op.create_index("ix_payments_receipt_number", "payments", ["receipt_number"], unique=True)

    # Classify existing pre-migration payment rows as legacy manual payments without fabricating amounts
    op.execute("UPDATE payments SET payment_provider = 'legacy_manual', is_legacy = true WHERE razorpay_order_id IS NULL")

    op.create_table(
        "razorpay_webhook_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.String(length=100), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("razorpay_order_id", sa.String(length=100), nullable=True),
        sa.Column("razorpay_payment_id", sa.String(length=100), nullable=True),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("processed", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_razorpay_webhook_events_event_id", "razorpay_webhook_events", ["event_id"], unique=True)
    op.create_index("ix_razorpay_webhook_events_event_type", "razorpay_webhook_events", ["event_type"])
    op.create_index("ix_razorpay_webhook_events_razorpay_order_id", "razorpay_webhook_events", ["razorpay_order_id"])
    op.create_index("ix_razorpay_webhook_events_razorpay_payment_id", "razorpay_webhook_events", ["razorpay_payment_id"])


def downgrade() -> None:
    op.drop_table("razorpay_webhook_events")
    op.drop_index("ix_payments_receipt_number", table_name="payments")
    op.drop_index("ix_payments_payment_environment", table_name="payments")
    op.drop_index("ix_payments_razorpay_payment_id", table_name="payments")
    op.drop_index("ix_payments_razorpay_order_id", table_name="payments")
    op.drop_index("ix_payments_payment_provider", table_name="payments")
    with op.batch_alter_table("payments") as batch_op:
        for col in [
            "captured_at",
            "receipt_number",
            "refund_amount_paise",
            "gateway_tax_paise",
            "gateway_fee_paise",
            "payment_method",
            "payment_environment",
            "currency",
            "captured_amount_paise",
            "expected_amount_paise",
            "razorpay_payment_id",
            "razorpay_order_id",
            "is_legacy",
            "payment_provider",
        ]:
            batch_op.drop_column(col)
