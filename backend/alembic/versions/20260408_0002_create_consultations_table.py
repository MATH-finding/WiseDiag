"""create consultations table

Revision ID: 20260408_0002
Revises: 20260408_0001
Create Date: 2026-04-08 01:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20260408_0002"
down_revision: str | None = "20260408_0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "consultations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("patient_id", sa.String(length=32), nullable=False),
        sa.Column("age_snapshot", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("gender_snapshot", sa.String(length=10), nullable=False, server_default=""),
        sa.Column("special_population", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("chief_complaint", sa.String(length=400), nullable=False, server_default=""),
        sa.Column("present_illness", sa.Text(), nullable=False, server_default=""),
        sa.Column("past_history", sa.Text(), nullable=False, server_default=""),
        sa.Column("allergy_history", sa.Text(), nullable=False, server_default=""),
        sa.Column("medication_history", sa.Text(), nullable=False, server_default=""),
        sa.Column("vital_signs", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("chronic_tags", postgresql.ARRAY(sa.String(length=80)), nullable=False, server_default="{}"),
        sa.Column("doctor_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("visit_date", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("risk_level", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("detected_flags", postgresql.ARRAY(sa.String(length=120)), nullable=False, server_default="{}"),
        sa.Column("referral_suggestion", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("safety_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("disclaimer", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_consultations_patient_id", "consultations", ["patient_id"], unique=False)
    op.create_index(
        "ix_consultations_patient_created_at",
        "consultations",
        ["patient_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_consultations_patient_created_at", table_name="consultations")
    op.drop_index("ix_consultations_patient_id", table_name="consultations")
    op.drop_table("consultations")
