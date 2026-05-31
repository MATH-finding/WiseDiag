"""add purpose and target_value to password_reset_codes

Revision ID: 20260415_0001
Revises: 20260414_0001
Create Date: 2026-04-15 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260415_0001"
down_revision: str | None = "20260414_0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "password_reset_codes",
        sa.Column("purpose", sa.String(length=40), nullable=False, server_default="password_reset"),
    )
    op.add_column(
        "password_reset_codes",
        sa.Column("target_value", sa.String(length=120), nullable=False, server_default=""),
    )
    op.create_index("ix_password_reset_codes_purpose", "password_reset_codes", ["purpose"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_password_reset_codes_purpose", table_name="password_reset_codes")
    op.drop_column("password_reset_codes", "target_value")
    op.drop_column("password_reset_codes", "purpose")
