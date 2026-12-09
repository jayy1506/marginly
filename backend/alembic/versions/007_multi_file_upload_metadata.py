"""Add instructions, storage_status, and file_checksum to files table

Revision ID: 007_multi_file_upload
Revises: 006_payment_status_varchar
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "007_multi_file_upload"
down_revision = "006_payment_status_varchar"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("files") as batch_op:
        batch_op.add_column(sa.Column("instructions", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("storage_status", sa.String(length=32), nullable=False, server_default="stored"))
        batch_op.add_column(sa.Column("file_checksum", sa.String(length=64), nullable=True))
    op.create_index("ix_files_file_checksum", "files", ["file_checksum"])


def downgrade() -> None:
    op.drop_index("ix_files_file_checksum", table_name="files")
    with op.batch_alter_table("files") as batch_op:
        batch_op.drop_column("file_checksum")
        batch_op.drop_column("storage_status")
        batch_op.drop_column("instructions")
