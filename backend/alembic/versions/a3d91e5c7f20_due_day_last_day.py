"""Allow a scheme's contribution due day to be 31, meaning the last day of the month (UAT-005)

Revision ID: a3d91e5c7f20
Revises: f7a2c9d41e60
"""
from alembic import op

revision = "a3d91e5c7f20"
down_revision = "f7a2c9d41e60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_scheme_contribution_day", "scheme", type_="check")
    op.create_check_constraint("ck_scheme_contribution_day", "scheme", "contribution_day BETWEEN 1 AND 31")


def downgrade() -> None:
    op.drop_constraint("ck_scheme_contribution_day", "scheme", type_="check")
    op.create_check_constraint("ck_scheme_contribution_day", "scheme", "contribution_day BETWEEN 1 AND 28")
