"""add consultation review fields

Revision ID: 20260408_0003
Revises: 20260408_0002
Create Date: 2026-04-08 02:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20260408_0003"
down_revision: str | None = "20260408_0002"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None



def upgrade() -> None:
    op.add_column(
        "consultations",
        sa.Column("review_status", sa.String(length=32), nullable=False, server_default="pending"),
    )
    op.add_column(
        "consultations",
        sa.Column("review_disposition", sa.String(length=40), nullable=False, server_default=""),
    )
    op.add_column(
        "consultations",
        sa.Column("review_note", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column(
        "consultations",
        sa.Column("reviewed_by_doctor_id", sa.String(length=64), nullable=False, server_default=""),
    )
    op.add_column(
        "consultations",
        sa.Column("reviewed_by_doctor_name", sa.String(length=80), nullable=False, server_default=""),
    )
    op.add_column(
        "consultations",
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )



def downgrade() -> None:
    op.drop_column("consultations", "reviewed_at")
    op.drop_column("consultations", "reviewed_by_doctor_name")
    op.drop_column("consultations", "reviewed_by_doctor_id")
    op.drop_column("consultations", "review_note")
    op.drop_column("consultations", "review_disposition")
    op.drop_column("consultations", "review_status")
