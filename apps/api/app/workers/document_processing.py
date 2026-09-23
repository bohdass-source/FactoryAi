import logging
from uuid import UUID

from sqlalchemy import delete

from app.ai.document_pipeline import chunk_pages, extract_pages
from app.ai.embeddings import embed_texts
from app.core.config import get_settings
from app.db.base import Document, DocumentChunk, DocumentStatus
from app.db.session import session_factory

logger = logging.getLogger(__name__)


def should_embed(records: list[DocumentChunk], ai_provider: str, llm_api_key: str) -> bool:
    return bool(records) and (ai_provider == "demo" or bool(llm_api_key))


async def process_document(document_id: UUID) -> None:
    async with session_factory() as session:
        document = await session.get(Document, document_id)
        if document is None:
            return
        document.processing_status = DocumentStatus.PROCESSING
        await session.commit()
        try:
            pages = extract_pages(document.file_path)
            chunks = chunk_pages(pages)
            await session.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
            records = [DocumentChunk(document_id=document.id, page=int(chunk["page"]), chunk_index=int(chunk["chunk_index"]), text=str(chunk["text"])) for chunk in chunks]
            settings = get_settings()
            if should_embed(records, settings.ai_provider, settings.llm_api_key):
                vectors = await embed_texts([record.text for record in records])
                for record, vector in zip(records, vectors, strict=True):
                    record.embedding = vector
            session.add_all(records)
            document.chunk_count = len(chunks)
            document.processing_status = DocumentStatus.READY
            await session.commit()
        except Exception:
            await session.rollback()
            document = await session.get(Document, document_id)
            if document is not None:
                document.processing_status = DocumentStatus.FAILED
                await session.commit()
            logger.exception("Document processing failed", extra={"document_id": str(document_id)})
