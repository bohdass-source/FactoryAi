from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.base import Document, DocumentStatus, Machine, User
from app.db.session import get_db
from app.schemas.document import DocumentRead, DocumentType
from app.workers.document_processing import process_document

router = APIRouter(prefix="/documents", tags=["documents"], dependencies=[Depends(get_current_user)])
UPLOAD_ROOT = Path("uploads")
MAX_SIZE = 25 * 1024 * 1024


@router.post("", response_model=DocumentRead, status_code=201)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    document_type: DocumentType = Form(...),
    machine_id: UUID | None = Form(default=None),
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Document:
    content = await file.read(MAX_SIZE + 1)
    if len(content) > MAX_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds 25MB limit")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=422, detail="Only valid PDF files are accepted")
    if file.content_type and file.content_type != "application/pdf":
        raise HTTPException(status_code=422, detail="Content-Type must be application/pdf")
    if machine_id and await session.get(Machine, machine_id) is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    document_id = uuid4()
    safe_name = Path(file.filename or "document.pdf").name
    target = UPLOAD_ROOT / str(document_id)
    target.mkdir(parents=True, exist_ok=True)
    path = target / safe_name
    path.write_bytes(content)
    document = Document(id=document_id, filename=safe_name, document_type=document_type, machine_id=machine_id, uploaded_by=user.id, processing_status=DocumentStatus.UPLOADED, file_path=str(path), file_size=len(content))
    session.add(document)
    await session.commit()
    await session.refresh(document)
    background_tasks.add_task(process_document, document.id)
    return document


@router.get("", response_model=list[DocumentRead])
async def list_documents(
    document_type: DocumentType | None = None,
    machine_id: UUID | None = None,
    processing_status: DocumentStatus | None = None,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Document]:
    filters = [Document.uploaded_by == user.id]
    if document_type:
        filters.append(Document.document_type == document_type)
    if machine_id:
        filters.append(Document.machine_id == machine_id)
    if processing_status:
        filters.append(Document.processing_status == processing_status)
    result = await session.scalars(select(Document).where(*filters).order_by(Document.created_at.desc()))
    return list(result.all())


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document(document_id: UUID, session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> Document:
    document = await session.scalar(select(Document).where(Document.id == document_id, Document.uploaded_by == user.id))
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: UUID, session: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    document = await session.scalar(select(Document).where(Document.id == document_id, Document.uploaded_by == user.id))
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    Path(document.file_path).unlink(missing_ok=True)
    await session.delete(document)
    await session.commit()
