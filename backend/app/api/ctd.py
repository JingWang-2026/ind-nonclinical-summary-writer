import uuid

from fastapi import APIRouter, Depends, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.domain import Evidence, GeneratedSection
from app.schemas.domain import (
    ClassificationRead,
    ClassificationUpdate,
    EvidenceRead,
    EvidenceUpdate,
    ExportRead,
    ExportRequest,
    GeneratedSectionRead,
    GeneratedSectionUpdate,
    QaIssueRead,
    QaIssueUpdate,
    StudyRecordRead,
    StudyRecordUpdate,
)
from app.services.classification import classify_document, update_classification
from app.services.evidence import confirm_all_project_evidence, extract_evidence, list_project_evidence, update_evidence
from app.services.export import export_docx, export_path
from app.services.qa import list_qa_issues, run_qa, update_qa_issue
from app.services.sections import generate_sections, list_sections, update_section
from app.services.studies import build_all_study_records, build_study_record, list_project_studies, update_study_record

router = APIRouter(tags=["ctd-workflow"])


@router.post("/api/documents/{document_id}/classify", response_model=ClassificationRead)
def classify_document_endpoint(document_id: uuid.UUID, db: Session = Depends(get_db)):
    return classify_document(db, document_id)


@router.patch("/api/documents/{document_id}/classification", response_model=ClassificationRead)
def update_classification_endpoint(document_id: uuid.UUID, payload: ClassificationUpdate, db: Session = Depends(get_db)):
    return update_classification(db, document_id, payload.document_type, payload.classification_confidence)


@router.post("/api/documents/{document_id}/extract", response_model=list[EvidenceRead])
def extract_evidence_endpoint(document_id: uuid.UUID, db: Session = Depends(get_db)):
    return extract_evidence(db, document_id)


@router.get("/api/documents/{document_id}/evidence", response_model=list[EvidenceRead])
def list_document_evidence(document_id: uuid.UUID, db: Session = Depends(get_db)):
    return db.scalars(select(Evidence).where(Evidence.document_id == document_id).order_by(Evidence.created_at.desc())).all()


@router.get("/api/projects/{project_id}/evidence", response_model=list[EvidenceRead])
def list_project_evidence_endpoint(project_id: uuid.UUID, db: Session = Depends(get_db)):
    return list_project_evidence(db, project_id)


@router.post("/api/projects/{project_id}/evidence/confirm-all", response_model=list[EvidenceRead])
def confirm_all_evidence_endpoint(project_id: uuid.UUID, db: Session = Depends(get_db)):
    return confirm_all_project_evidence(db, project_id)


@router.patch("/api/evidence/{evidence_id}", response_model=EvidenceRead)
def update_evidence_endpoint(evidence_id: uuid.UUID, payload: EvidenceUpdate, db: Session = Depends(get_db)):
    return update_evidence(db, evidence_id, payload.model_dump(exclude_unset=True))


@router.post("/api/documents/{document_id}/study-record", response_model=StudyRecordRead)
def build_study_record_endpoint(document_id: uuid.UUID, db: Session = Depends(get_db)):
    return build_study_record(db, document_id)


@router.post("/api/projects/{project_id}/study-records/build", response_model=list[StudyRecordRead])
def build_all_study_records_endpoint(project_id: uuid.UUID, db: Session = Depends(get_db)):
    return build_all_study_records(db, project_id)


@router.get("/api/projects/{project_id}/study-records", response_model=list[StudyRecordRead])
def list_project_studies_endpoint(project_id: uuid.UUID, db: Session = Depends(get_db)):
    return list_project_studies(db, project_id)


@router.patch("/api/study-records/{study_record_id}", response_model=StudyRecordRead)
def update_study_record_endpoint(study_record_id: uuid.UUID, payload: StudyRecordUpdate, db: Session = Depends(get_db)):
    return update_study_record(db, study_record_id, payload.model_dump(exclude_unset=True))


@router.post("/api/projects/{project_id}/sections/generate", response_model=list[GeneratedSectionRead])
def generate_sections_endpoint(project_id: uuid.UUID, db: Session = Depends(get_db)):
    return generate_sections(db, project_id)


@router.get("/api/projects/{project_id}/sections", response_model=list[GeneratedSectionRead])
def list_sections_endpoint(project_id: uuid.UUID, db: Session = Depends(get_db)):
    return list_sections(db, project_id)


@router.get("/api/sections/{section_id}", response_model=GeneratedSectionRead)
def get_section_endpoint(section_id: uuid.UUID, db: Session = Depends(get_db)):
    return db.get(GeneratedSection, section_id)


@router.patch("/api/sections/{section_id}", response_model=GeneratedSectionRead)
def update_section_endpoint(section_id: uuid.UUID, payload: GeneratedSectionUpdate, db: Session = Depends(get_db)):
    return update_section(db, section_id, payload.model_dump(exclude_unset=True))


@router.post("/api/projects/{project_id}/qa/run", response_model=list[QaIssueRead])
def run_qa_endpoint(project_id: uuid.UUID, db: Session = Depends(get_db)):
    return run_qa(db, project_id)


@router.get("/api/projects/{project_id}/qa/issues", response_model=list[QaIssueRead])
def list_qa_issues_endpoint(project_id: uuid.UUID, db: Session = Depends(get_db)):
    return list_qa_issues(db, project_id)


@router.patch("/api/qa/issues/{issue_id}", response_model=QaIssueRead)
def update_qa_issue_endpoint(issue_id: uuid.UUID, payload: QaIssueUpdate, db: Session = Depends(get_db)):
    return update_qa_issue(db, issue_id, payload.status)


@router.post("/api/projects/{project_id}/export/docx", response_model=ExportRead, status_code=status.HTTP_201_CREATED)
def export_docx_endpoint(project_id: uuid.UUID, payload: ExportRequest, db: Session = Depends(get_db)):
    exported = export_docx(db, project_id, payload.mode, payload.section_numbers)
    return {key: exported[key] for key in ["export_id", "file_name", "download_url"]}


@router.get("/api/exports/{export_id}/download")
def download_export_endpoint(export_id: str):
    path = export_path(export_id)
    return FileResponse(path, filename=path.name, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

