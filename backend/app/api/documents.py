import uuid

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.domain import Document, DocumentChunk, DocumentTable
from app.schemas.domain import (
    DocumentMetadataCreate,
    DocumentRead,
    ParsedDocumentRead,
    TaskRead,
)
from app.services.documents import (
    create_document_metadata,
    delete_document,
    document_or_404,
    save_upload,
    serialize_document,
)
from app.tasks.queue import enqueue_parse_document

router = APIRouter(tags=["documents"])


@router.post("/api/projects/{project_id}/documents", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
def upload_document(project_id: uuid.UUID, file: UploadFile = File(...), db: Session = Depends(get_db)):
    document = save_upload(db, project_id, file)
    return serialize_document(db, document)


@router.post("/api/projects/{project_id}/documents/metadata", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
def create_document_metadata_endpoint(project_id: uuid.UUID, payload: DocumentMetadataCreate, db: Session = Depends(get_db)):
    document = create_document_metadata(db, project_id, payload.file_name, payload.file_type, payload.storage_path)
    return serialize_document(db, document)


@router.get("/api/projects/{project_id}/documents", response_model=list[DocumentRead])
def list_project_documents(project_id: uuid.UUID, db: Session = Depends(get_db)):
    documents = db.scalars(select(Document).where(Document.project_id == project_id).order_by(Document.created_at.desc())).all()
    return [serialize_document(db, document) for document in documents]


@router.get("/api/documents/{document_id}", response_model=DocumentRead)
def get_document(document_id: uuid.UUID, db: Session = Depends(get_db)):
    return serialize_document(db, document_or_404(db, document_id))


@router.get("/api/documents/{document_id}/parsed", response_model=ParsedDocumentRead)
def get_parsed_document(document_id: uuid.UUID, db: Session = Depends(get_db)):
    document = document_or_404(db, document_id)
    chunks = db.scalars(select(DocumentChunk).where(DocumentChunk.document_id == document.id).order_by(DocumentChunk.page, DocumentChunk.paragraph_index)).all()
    tables = db.scalars(select(DocumentTable).where(DocumentTable.document_id == document.id).order_by(DocumentTable.page, DocumentTable.created_at)).all()
    return {"document": serialize_document(db, document), "chunks": chunks, "tables": tables}


@router.delete("/api/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document_endpoint(document_id: uuid.UUID, db: Session = Depends(get_db)):
    delete_document(db, document_id)
    return None


@router.post("/api/documents/{document_id}/parse", response_model=TaskRead)
def parse_document_endpoint(document_id: uuid.UUID):
    return enqueue_parse_document(document_id)

