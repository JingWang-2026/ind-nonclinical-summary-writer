import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.domain import Document, Evidence, StudyRecord
from app.services.documents import document_or_404

APPROVED_EVIDENCE_STATUSES = {"confirmed", "corrected"}


def build_study_record(db: Session, document_id: uuid.UUID) -> StudyRecord:
    document = document_or_404(db, document_id)
    evidence = db.scalars(
        select(Evidence).where(Evidence.document_id == document.id, Evidence.status.in_(APPROVED_EVIDENCE_STATUSES))
    ).all()
    if not evidence:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No confirmed or corrected evidence is available for this document")

    grouped = _group_evidence(evidence)
    db.execute(delete(StudyRecord).where(StudyRecord.document_id == document.id))
    record = StudyRecord(
        project_id=document.project_id,
        document_id=document.id,
        study_title=_first(grouped, "study_title") or document.file_name,
        study_type=document.document_type or _first(grouped, "study_type"),
        species=_first(grouped, "species"),
        strain=_first(grouped, "strain"),
        route=_first(grouped, "route"),
        dose_levels=_list_values(grouped, "dose_levels"),
        duration=_first(grouped, "study_duration"),
        recovery_period=_first(grouped, "recovery_period"),
        group_size=_first(grouped, "group_size"),
        endpoints=_split_values(_first(grouped, "endpoints")),
        key_findings=_list_values(grouped, "key_findings"),
        noael=_first(grouped, "noael"),
        hnstd=_first(grouped, "hnstd"),
        mtd=_first(grouped, "mtd"),
        exposure_parameters={
            "cmax": _first(grouped, "cmax"),
            "auc": _first(grouped, "auc"),
        },
        evidence_ids=[str(item.id) for item in evidence],
        review_status="pending",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_project_studies(db: Session, project_id: uuid.UUID) -> list[StudyRecord]:
    return db.scalars(select(StudyRecord).where(StudyRecord.project_id == project_id).order_by(StudyRecord.created_at.desc())).all()


def update_study_record(db: Session, study_record_id: uuid.UUID, updates: dict) -> StudyRecord:
    record = db.get(StudyRecord, study_record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study record not found")
    for key, value in updates.items():
        if value is not None:
            setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def build_all_study_records(db: Session, project_id: uuid.UUID) -> list[StudyRecord]:
    documents = db.scalars(select(Document).where(Document.project_id == project_id)).all()
    records: list[StudyRecord] = []
    for document in documents:
        approved = db.scalars(select(Evidence).where(Evidence.document_id == document.id, Evidence.status.in_(APPROVED_EVIDENCE_STATUSES)).limit(1)).first()
        if approved:
            records.append(build_study_record(db, document.id))
    return records


def _group_evidence(evidence: list[Evidence]) -> dict[str, list[Evidence]]:
    grouped: dict[str, list[Evidence]] = {}
    for item in evidence:
        grouped.setdefault(item.field_name, []).append(item)
    return grouped


def _first(grouped: dict[str, list[Evidence]], field_name: str) -> str | None:
    values = grouped.get(field_name) or []
    return values[0].field_value if values else None


def _list_values(grouped: dict[str, list[Evidence]], field_name: str) -> list[str]:
    values: list[str] = []
    for item in grouped.get(field_name) or []:
        for value in _split_values(item.field_value):
            if value not in values:
                values.append(value)
    return values


def _split_values(value: str | None) -> list[str]:
    if not value:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]
