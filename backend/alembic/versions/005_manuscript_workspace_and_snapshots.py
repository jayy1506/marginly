"""manuscript workspace, original submission snapshots, and revision history

Revision ID: 005_manuscript_workspace
Revises: 004_payment_ledger
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "005_manuscript_workspace"
down_revision = "004_payment_ledger"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("requests") as batch_op:
        batch_op.add_column(sa.Column("original_submission_json", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("submission_version", sa.Integer(), nullable=False, server_default="1"))
        batch_op.add_column(sa.Column("schema_version", sa.String(length=16), nullable=False, server_default="1.0"))
        batch_op.add_column(sa.Column("updated_requirements_json", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("editorial_checklist_json", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("internal_notes", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("review_observations", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0"))

    with op.batch_alter_table("files") as batch_op:
        batch_op.add_column(sa.Column("document_category", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"))
        batch_op.add_column(sa.Column("validation_status", sa.String(length=32), nullable=False, server_default="validated"))

    op.create_table(
        "manuscript_revisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("request_id", sa.Integer(), sa.ForeignKey("requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("requested_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("revision_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="requested"),
        sa.Column("previous_deliverables_json", sa.Text(), nullable=True),
        sa.Column("updated_deliverables_json", sa.Text(), nullable=True),
        sa.Column("requested_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_manuscript_revisions_request_id", "manuscript_revisions", ["request_id"])
    op.create_index("ix_manuscript_revisions_status", "manuscript_revisions", ["status"])


def downgrade() -> None:
    op.drop_index("ix_manuscript_revisions_status", table_name="manuscript_revisions")
    op.drop_index("ix_manuscript_revisions_request_id", table_name="manuscript_revisions")
    op.drop_table("manuscript_revisions")

    with op.batch_alter_table("files") as batch_op:
        batch_op.drop_column("validation_status")
        batch_op.drop_column("version_number")
        batch_op.drop_column("document_category")

    with op.batch_alter_table("requests") as batch_op:
        batch_op.drop_column("progress_percent")
        batch_op.drop_column("review_observations")
        batch_op.drop_column("internal_notes")
        batch_op.drop_column("editorial_checklist_json")
        batch_op.drop_column("updated_requirements_json")
        batch_op.drop_column("schema_version")
        batch_op.drop_column("submission_version")
        batch_op.drop_column("original_submission_json")
