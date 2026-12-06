"""commercial_saas_features

Revision ID: 002_commercial_saas
Revises: 805dae2c04e6
Create Date: 2026-12-06 14:15:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "002_commercial_saas"
down_revision: Union[str, Sequence[str], None] = "805dae2c04e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Extend RequestStatus enum on PostgreSQL if needed
    if op.get_bind().dialect.name == "postgresql":
        for val in ("REVISION_REQUESTED", "COMPLETED", "CANCELLED", "REFUND_PENDING", "REFUNDED"):
            op.execute(f"ALTER TYPE requeststatus ADD VALUE IF NOT EXISTS '{val}'")

    op.add_column("users", sa.Column("marketing_consent", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column("users", sa.Column("referral_code", sa.String(length=32), nullable=True))
    op.add_column("users", sa.Column("is_deleted", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_index(op.f("ix_users_referral_code"), "users", ["referral_code"], unique=True)

    op.add_column("requests", sa.Column("coupon_code", sa.String(length=40), nullable=True))
    op.add_column("requests", sa.Column("discount_amount", sa.Integer(), server_default="0", nullable=False))
    op.add_column("requests", sa.Column("tax_amount", sa.Integer(), server_default="0", nullable=False))
    op.add_column("requests", sa.Column("invoice_number", sa.String(length=40), nullable=True))
    op.add_column("requests", sa.Column("refund_amount", sa.Integer(), server_default="0", nullable=False))
    op.add_column("requests", sa.Column("refund_reason", sa.Text(), nullable=True))
    op.create_index(op.f("ix_requests_invoice_number"), "requests", ["invoice_number"], unique=True)

    op.create_table(
        "coupons",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("discount_type", sa.String(length=16), nullable=False),
        sa.Column("discount_value", sa.Integer(), nullable=False),
        sa.Column("min_order_value", sa.Integer(), nullable=False),
        sa.Column("max_uses", sa.Integer(), nullable=True),
        sa.Column("current_uses", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_coupons_code"), "coupons", ["code"], unique=True)

    op.create_table(
        "referrals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("referrer_user_id", sa.Integer(), nullable=False),
        sa.Column("referral_code", sa.String(length=32), nullable=False),
        sa.Column("referred_user_id", sa.Integer(), nullable=True),
        sa.Column("discount_amount", sa.Integer(), nullable=False),
        sa.Column("redeemed", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["referrer_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["referred_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_referrals_referral_code"), "referrals", ["referral_code"], unique=True)

    op.create_table(
        "expenses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("expense_date", sa.String(length=20), nullable=False),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "support_tickets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.Integer(), nullable=True),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("admin_reply", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["request_id"], ["requests.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_notifications_idempotency_key"), "notifications", ["idempotency_key"], unique=True)

    op.create_table(
        "feedback_surveys",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.Integer(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("marketing_consent", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["request_id"], ["requests.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_id"),
    )

    op.create_table(
        "analytics_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_name", sa.String(length=64), nullable=False),
        sa.Column("service_type", sa.String(length=32), nullable=True),
        sa.Column("source", sa.String(length=64), nullable=True),
        sa.Column("session_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("analytics_events")
    op.drop_table("feedback_surveys")
    op.drop_index(op.f("ix_notifications_idempotency_key"), table_name="notifications")
    op.drop_table("notifications")
    op.drop_table("support_tickets")
    op.drop_table("expenses")
    op.drop_index(op.f("ix_referrals_referral_code"), table_name="referrals")
    op.drop_table("referrals")
    op.drop_index(op.f("ix_coupons_code"), table_name="coupons")
    op.drop_table("coupons")
    op.drop_index(op.f("ix_requests_invoice_number"), table_name="requests")
    op.drop_column("requests", "refund_reason")
    op.drop_column("requests", "refund_amount")
    op.drop_column("requests", "invoice_number")
    op.drop_column("requests", "tax_amount")
    op.drop_column("requests", "discount_amount")
    op.drop_column("requests", "coupon_code")
    op.drop_index(op.f("ix_users_referral_code"), table_name="users")
    op.drop_column("users", "is_deleted")
    op.drop_column("users", "referral_code")
    op.drop_column("users", "marketing_consent")
