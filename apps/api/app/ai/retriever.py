from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Document, DocumentChunk, DocumentStatus


async def similarity_search(
    session: AsyncSession,
    query_embedding: list[float],
    top_k: int = 5,
    machine_id: UUID | None = None,
    document_id: UUID | None = None,
    owner_id: UUID | None = None,
    relevance_threshold: float = 0.0,
) -> list[dict]:
    distance = DocumentChunk.embedding.cosine_distance(query_embedding)
    query = (
        select(DocumentChunk, Document.filename, Document.document_type, distance.label("distance"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(Document.processing_status == DocumentStatus.READY, DocumentChunk.embedding.is_not(None), distance <= 1 - relevance_threshold)
        .order_by(distance)
        .limit(min(top_k, 20))
    )
    if machine_id:
        query = query.where(Document.machine_id == machine_id)
    if document_id:
        query = query.where(Document.id == document_id)
    if owner_id:
        query = query.where(Document.uploaded_by == owner_id)
    rows = (await session.execute(query)).all()
    return [{"id": str(chunk.id), "document_id": str(chunk.document_id), "text": chunk.text, "page": chunk.page, "chunk_index": chunk.chunk_index, "filename": filename, "document_type": document_type, "score": 1 - float(distance_value)} for chunk, filename, document_type, distance_value in rows]
