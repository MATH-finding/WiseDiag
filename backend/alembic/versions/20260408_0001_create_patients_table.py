"""create patients table

Revision ID: 20260408_0001
Revises:
Create Date: 2026-04-08 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20260408_0001"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "patients",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("patient_name", sa.String(length=80), nullable=False),
        sa.Column("age", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("gender", sa.String(length=10), nullable=False, server_default=""),
        sa.Column("special_population", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("chief_complaint", sa.String(length=400), nullable=False, server_default=""),
        sa.Column("present_illness", sa.Text(), nullable=False, server_default=""),
        sa.Column("past_history", sa.Text(), nullable=False, server_default=""),
        sa.Column("allergy_history", sa.Text(), nullable=False, server_default=""),
        sa.Column("medication_history", sa.Text(), nullable=False, server_default=""),
        sa.Column("vital_signs", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("chronic_tags", postgresql.ARRAY(sa.String(length=80)), nullable=False, server_default="{}"),
        sa.Column("last_visit", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("last_doctor_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_patients_patient_name", "patients", ["patient_name"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_patients_patient_name", table_name="patients")
    op.drop_table("patients")
