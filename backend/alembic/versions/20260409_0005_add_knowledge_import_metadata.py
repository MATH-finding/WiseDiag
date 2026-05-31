"""add knowledge import metadata

Revision ID: 20260409_0005
Revises: 20260409_0004
Create Date: 2026-04-09 13:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20260409_0005"
down_revision: str | None = "20260409_0004"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None



def upgrade() -> None:
    op.add_column(
        "knowledge_documents",
        sa.Column("original_filename", sa.String(length=260), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("mime_type", sa.String(length=120), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("import_status", sa.String(length=40), nullable=False, server_default="ready"),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("chunk_count", sa.Integer(), nullable=False, server_default="0"),
    )



def downgrade() -> None:
    op.drop_column("knowledge_documents", "chunk_count")
    op.drop_column("knowledge_documents", "import_status")
    op.drop_column("knowledge_documents", "mime_type")
    op.drop_column("knowledge_documents", "original_filename")
