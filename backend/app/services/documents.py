import shutil
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.domain import Document, DocumentChunk, DocumentTable, Project
from app.services.document_parser import SUPPORTED_TYPES, parse_document_file


def project_or_404(db: Session, project_id: uuid.UUID) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


def document_or_404(db: Session, document_id: uuid.UUID) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document


def serialize_project(db: Session, project: Project) -> dict:
    document_count = db.scalar(select(func.count()).select_from(Document).where(Document.project_id == project.id)) or 0
    chunk_count = (
        db.scalar(
            select(func.count())
            .select_from(DocumentChunk)
            .join(Document, Document.id == DocumentChunk.document_id)
            .where(Document.project_id == project.id)
        )
        or 0
    )
    table_count = (
        db.scalar(
            select(func.count())
            .select_from(DocumentTable)
            .join(Document, Document.id == DocumentTable.document_id)
            .where(Document.project_id == project.id)
        )
        or 0
    )
    data = project.__dict__.copy()
    data.update(document_count=document_count, chunk_count=chunk_count, table_count=table_count)
    return data


def serialize_document(db: Session, document: Document) -> dict:
    chunk_count = db.scalar(select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_id == document.id)) or 0
    table_count = db.scalar(select(func.count()).select_from(DocumentTable).where(DocumentTable.document_id == document.id)) or 0
    data = document.__dict__.copy()
    data.update(chunk_count=chunk_count, table_count=table_count)
    return data


def save_upload(db: Session, project_id: uuid.UUID, upload: UploadFile) -> Document:
    project_or_404(db, project_id)
    filename = upload.filename or "uploaded-file"
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Supported: {', '.join(sorted(SUPPORTED_TYPES))}",
        )

    settings = get_settings()
    storage_name = f"{uuid.uuid4()}{suffix}"
    storage_path = settings.storage_dir / storage_name
    bytes_written = 0
    with storage_path.open("wb") as buffer:
        while chunk := upload.file.read(1024 * 1024):
            bytes_written += len(chunk)
            if bytes_written > settings.max_upload_bytes:
                storage_path.unlink(missing_ok=True)
                raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File is too large")
            buffer.write(chunk)

    document = Document(
        project_id=project_id,
        file_name=filename,
        file_type=suffix.lstrip("."),
        storage_path=str(storage_path),
        parse_status="uploaded",
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def create_document_metadata(db: Session, project_id: uuid.UUID, file_name: str, file_type: str, storage_path: str) -> Document:
    project_or_404(db, project_id)
    document = Document(project_id=project_id, file_name=file_name, file_type=file_type, storage_path=storage_path)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def delete_document(db: Session, document_id: uuid.UUID) -> None:
    document = document_or_404(db, document_id)
    path = Path(document.storage_path)
    db.delete(document)
    db.commit()
    path.unlink(missing_ok=True)


def parse_and_store_document(db: Session, document_id: uuid.UUID) -> Document:
    document = document_or_404(db, document_id)
    document.parse_status = "parsing"
    document.parse_error = None
    db.commit()

    try:
        parsed = parse_document_file(Path(document.storage_path))
        db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
        db.execute(delete(DocumentTable).where(DocumentTable.document_id == document.id))
        for chunk in parsed.chunks:
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    section_title=chunk.section_title,
                    text=chunk.text,
                    page=chunk.page,
                    paragraph_index=chunk.paragraph_index,
                    token_count=chunk.token_count,
                )
            )
        for table in parsed.tables:
            db.add(
                DocumentTable(
                    document_id=document.id,
                    caption=table.caption,
                    page=table.page,
                    raw_markdown=table.raw_markdown,
                    table_json={"rows": table.rows},
                )
            )
        document.parse_status = "parsed"
        db.commit()
    except Exception as exc:
        document.parse_status = "failed"
        document.parse_error = str(exc)
        db.commit()
        raise
    db.refresh(document)
    return document


def copy_sample_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)

