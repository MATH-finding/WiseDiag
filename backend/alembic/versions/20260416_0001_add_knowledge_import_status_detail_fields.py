"""add knowledge import status detail fields

Revision ID: 20260416_0001
Revises: 20260415_0001
Create Date: 2026-04-16 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20260416_0001"
down_revision: str | None = "20260415_0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "knowledge_documents",
        sa.Column("import_error_message", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("import_started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("import_finished_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.execute(
        """
        UPDATE knowledge_documents
        SET import_finished_at = COALESCE(updated_at, created_at, now())
        WHERE import_status IN ('ready', 'superseded')
          AND import_finished_at IS NULL
        """
    )

    op.execute(
        """
        UPDATE knowledge_documents
        SET import_error_message = ''
        WHERE import_error_message IS NULL
        """
    )


def downgrade() -> None:
    op.drop_column("knowledge_documents", "import_finished_at")
    op.drop_column("knowledge_documents", "import_started_at")
    op.drop_column("knowledge_documents", "import_error_message")
