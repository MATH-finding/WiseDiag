"""add rag library document metadata

Revision ID: 20260411_0008
Revises: 20260410_0007
Create Date: 2026-04-11 00:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20260411_0008"
down_revision: str | None = "20260410_0007"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "knowledge_documents",
        sa.Column("category", sa.String(length=60), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("tags_text", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("is_retrieval_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_knowledge_documents_category", "knowledge_documents", ["category"], unique=False)
    op.create_index("ix_knowledge_documents_is_published", "knowledge_documents", ["is_published"], unique=False)
    op.create_index(
        "ix_knowledge_documents_is_retrieval_enabled",
        "knowledge_documents",
        ["is_retrieval_enabled"],
        unique=False,
    )

    op.execute(
        """
        UPDATE knowledge_documents
        SET
            category = CASE
                WHEN source_kind = 'seed' THEN '示例知识'
                ELSE ''
            END,
            summary = CASE
                WHEN source_kind = 'seed' THEN title
                ELSE ''
            END,
            is_published = CASE
                WHEN source_kind = 'seed' THEN TRUE
                WHEN source_kind = 'uploaded_pdf' AND is_active = TRUE AND import_status = 'ready' THEN TRUE
                ELSE FALSE
            END,
            is_retrieval_enabled = CASE
                WHEN source_kind = 'seed' THEN TRUE
                WHEN source_kind = 'uploaded_pdf' AND is_active = TRUE AND import_status = 'ready' THEN TRUE
                ELSE FALSE
            END,
            published_at = CASE
                WHEN source_kind = 'seed' THEN COALESCE(updated_at, created_at, now())
                WHEN source_kind = 'uploaded_pdf' AND is_active = TRUE AND import_status = 'ready' THEN COALESCE(updated_at, created_at, now())
                ELSE NULL
            END
        """
    )


def downgrade() -> None:
    op.drop_index("ix_knowledge_documents_is_retrieval_enabled", table_name="knowledge_documents")
    op.drop_index("ix_knowledge_documents_is_published", table_name="knowledge_documents")
    op.drop_index("ix_knowledge_documents_category", table_name="knowledge_documents")
    op.drop_column("knowledge_documents", "published_at")
    op.drop_column("knowledge_documents", "is_retrieval_enabled")
    op.drop_column("knowledge_documents", "is_published")
    op.drop_column("knowledge_documents", "summary")
    op.drop_column("knowledge_documents", "tags_text")
    op.drop_column("knowledge_documents", "category")
