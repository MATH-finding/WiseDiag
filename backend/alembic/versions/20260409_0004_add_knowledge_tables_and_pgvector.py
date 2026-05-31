"""add knowledge tables and pgvector

Revision ID: 20260409_0004
Revises: 20260408_0003
Create Date: 2026-04-09 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

from app.modules.knowledge.constants import EMBEDDING_DIMENSIONS

# revision identifiers, used by Alembic.
revision: str = "20260409_0004"
down_revision: str | None = "20260408_0003"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None



def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("source_kind", sa.String(length=40), nullable=False, server_default="seed"),
        sa.Column("updated_label", sa.String(length=40), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_knowledge_documents_slug", "knowledge_documents", ["slug"], unique=False)

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("document_slug", sa.String(length=120), nullable=False),
        sa.Column("topic", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("section_title", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("snippet", sa.Text(), nullable=False, server_default=""),
        sa.Column("keywords_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("relevance_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("special_population", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("embedding", Vector(EMBEDDING_DIMENSIONS), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["document_slug"], ["knowledge_documents.slug"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_chunks_document_slug", "knowledge_chunks", ["document_slug"], unique=False)
    op.create_index("ix_knowledge_chunks_topic", "knowledge_chunks", ["topic"], unique=False)



def downgrade() -> None:
    op.drop_index("ix_knowledge_chunks_topic", table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_document_slug", table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")
    op.drop_index("ix_knowledge_documents_slug", table_name="knowledge_documents")
    op.drop_table("knowledge_documents")
