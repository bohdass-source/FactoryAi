from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.db.base import DocumentStatus

DocumentType = Literal["machine_manual", "maintenance_manual", "troubleshooting_guide", "safety_manual", "service_report", "tech_spec"]


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    document_type: str
    machine_id: UUID | None
    uploaded_by: UUID
    processing_status: DocumentStatus
    chunk_count: int
    file_size: int
    created_at: datetime
