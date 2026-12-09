"""Convert payments.status from native PG enum to VARCHAR(32) for new statuses

Revision ID: 006_payment_status_varchar
Revises: 005_manuscript_workspace
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "006_payment_status_varchar"
down_revision = "005_manuscript_workspace"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE payments ALTER COLUMN status TYPE VARCHAR(32) USING LOWER(status::text)")
        op.execute("DROP TYPE IF EXISTS paymentstatus")


def downgrade() -> None:
    pass
