from uuid import UUID

from pydantic import BaseModel, Field


class RagSource(BaseModel):
    document_id: UUID
    filename: str
    page: int
    chunk_id: UUID
    chunk_index: int
    score: float


class RagRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    machine_id: UUID | None = None
    document_id: UUID | None = None


class RagResponse(BaseModel):
    answer: str
    sources: list[RagSource]
    used_context: bool
