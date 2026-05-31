"""add knowledge document lifecycle metadata

Revision ID: 20260409_0006
Revises: 20260409_0005
Create Date: 2026-04-09 18:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20260409_0006"
down_revision: str | None = "20260409_0005"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None



def upgrade() -> None:
    op.add_column(
        "knowledge_documents",
        sa.Column("normalized_title", sa.String(length=200), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("file_checksum", sa.String(length=64), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_knowledge_documents_normalized_title", "knowledge_documents", ["normalized_title"], unique=False)
    op.create_index("ix_knowledge_documents_file_checksum", "knowledge_documents", ["file_checksum"], unique=False)
    op.create_index("ix_knowledge_documents_is_active", "knowledge_documents", ["is_active"], unique=False)

    op.add_column(
        "knowledge_chunks",
        sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "knowledge_chunks",
        sa.Column("page_number", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "knowledge_chunks",
        sa.Column("snippet_hash", sa.String(length=64), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_chunks",
        sa.Column("quality_score", sa.Float(), nullable=False, server_default="0"),
    )
    op.create_index("ix_knowledge_chunks_snippet_hash", "knowledge_chunks", ["snippet_hash"], unique=False)



def downgrade() -> None:
    op.drop_index("ix_knowledge_chunks_snippet_hash", table_name="knowledge_chunks")
    op.drop_column("knowledge_chunks", "quality_score")
    op.drop_column("knowledge_chunks", "snippet_hash")
    op.drop_column("knowledge_chunks", "page_number")
    op.drop_column("knowledge_chunks", "chunk_index")

    op.drop_index("ix_knowledge_documents_is_active", table_name="knowledge_documents")
    op.drop_index("ix_knowledge_documents_file_checksum", table_name="knowledge_documents")
    op.drop_index("ix_knowledge_documents_normalized_title", table_name="knowledge_documents")
    op.drop_column("knowledge_documents", "is_active")
    op.drop_column("knowledge_documents", "file_checksum")
    op.drop_column("knowledge_documents", "normalized_title")
