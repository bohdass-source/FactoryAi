"""add hnsw index for document embeddings

Revision ID: 4053277f83e6
Revises: 0002_add_ai_message_route
Create Date: 2026-09-15 10:10:28.494563

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "4053277f83e6"
down_revision: Union[str, None] = "0002_add_ai_message_route"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add an HNSW cosine-distance index for document embeddings."""
    op.execute(
        """
        CREATE INDEX ix_document_chunks_embedding_hnsw
        ON document_chunks
        USING hnsw (embedding vector_cosine_ops)
        """
    )


def downgrade() -> None:
    """Remove the HNSW document embedding index."""
    op.execute(
        """
        DROP INDEX IF EXISTS ix_document_chunks_embedding_hnsw
        """
    )
