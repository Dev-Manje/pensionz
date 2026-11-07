"""Index audit events by time: the Audit screen lists newest first

Revision ID: f7a2c9d41e60
Revises: c8e2f4a61d07
"""
from alembic import op

revision = "f7a2c9d41e60"
down_revision = "c8e2f4a61d07"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_audit_event_created_at", "audit_event", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_audit_event_created_at", table_name="audit_event")
