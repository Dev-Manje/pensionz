"""Remittance redesign (UAT 2026-11-08/18): GLA, brokerage and admin charges and a change status on schedule
lines, a charges total on schedules, and the officer's combined submission (schedule(s) + payment + documents)

Revision ID: b7e3c1d94a52
Revises: a3d91e5c7f20
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "b7e3c1d94a52"
down_revision = "a3d91e5c7f20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "remittance_submission",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("fund_id", UUID(as_uuid=True), sa.ForeignKey("fund.id"), nullable=False),
        sa.Column("scheme_id", UUID(as_uuid=True), sa.ForeignKey("scheme.id"), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=True),
        sa.Column("payment_date", sa.Date(), nullable=True),
        sa.Column("payment_method", sa.String(20), nullable=True),
        sa.Column("payer_reference", sa.String(80), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("proof_storage_key", sa.String(300), nullable=True),
        sa.Column("proof_filename", sa.String(200), nullable=True),
        sa.Column("proof_content_type", sa.String(100), nullable=True),
        sa.Column("documents_storage_key", sa.String(300), nullable=True),
        sa.Column("documents_filename", sa.String(200), nullable=True),
        sa.Column("documents_content_type", sa.String(100), nullable=True),
        sa.Column("receipt_id", UUID(as_uuid=True), sa.ForeignKey("contribution_receipt.id"), nullable=True),
        sa.Column("created_by_user_id", UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=True),
        sa.Column("submitted_by_user_id", UUID(as_uuid=True), sa.ForeignKey("user.id"), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_remittance_submission_fund_id", "remittance_submission", ["fund_id"])
    op.create_index("ix_remittance_submission_scheme_id", "remittance_submission", ["scheme_id"])
    op.create_index("ix_remittance_submission_status", "remittance_submission", ["status"])
    op.create_index("ix_remittance_submission_receipt_id", "remittance_submission", ["receipt_id"])

    op.add_column("contribution_schedule", sa.Column("total_charges", sa.Numeric(18, 2), nullable=False, server_default="0"))
    op.add_column("contribution_schedule", sa.Column("submission_id", UUID(as_uuid=True), sa.ForeignKey("remittance_submission.id"), nullable=True))
    op.create_index("ix_contribution_schedule_submission_id", "contribution_schedule", ["submission_id"])
    for column in ("gla", "brokerage", "admin"):
        op.add_column("contribution_schedule_line", sa.Column(column, sa.Numeric(18, 2), nullable=False, server_default="0"))
    op.add_column("contribution_schedule_line", sa.Column("change", sa.String(10), nullable=True))


def downgrade() -> None:
    op.drop_column("contribution_schedule_line", "change")
    for column in ("admin", "brokerage", "gla"):
        op.drop_column("contribution_schedule_line", column)
    op.drop_index("ix_contribution_schedule_submission_id", "contribution_schedule")
    op.drop_column("contribution_schedule", "submission_id")
    op.drop_column("contribution_schedule", "total_charges")
    op.drop_table("remittance_submission")
