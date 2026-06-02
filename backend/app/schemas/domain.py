from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProjectBase(BaseModel):
    project_name: str = Field(min_length=1)
    drug_name: str | None = None
    indication: str | None = None
    drug_type: str | None = None
    route: str | None = None
    dosage_form: str | None = None
    target_region: str | None = None
    language: str = "zh-CN"


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    project_name: str | None = None
    drug_name: str | None = None
    indication: str | None = None
    drug_type: str | None = None
    route: str | None = None
    dosage_form: str | None = None
    target_region: str | None = None
    language: str | None = None


class ProjectRead(ProjectBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    document_count: int = 0
    chunk_count: int = 0
    table_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class DocumentRead(BaseModel):
    id: UUID
    project_id: UUID
    file_name: str
    file_type: str
    storage_path: str
    document_type: str | None = None
    parse_status: str
    classification_confidence: float | None = None
    parse_error: str | None = None
    created_at: datetime
    updated_at: datetime
    chunk_count: int = 0
    table_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class DocumentMetadataCreate(BaseModel):
    file_name: str
    file_type: str
    storage_path: str


class DocumentChunkRead(BaseModel):
    id: UUID
    document_id: UUID
    section_title: str | None
    text: str
    page: int | None
    paragraph_index: int | None
    token_count: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentTableRead(BaseModel):
    id: UUID
    document_id: UUID
    caption: str | None
    page: int | None
    raw_markdown: str | None
    table_json: dict | list | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ParsedDocumentRead(BaseModel):
    document: DocumentRead
    chunks: list[DocumentChunkRead]
    tables: list[DocumentTableRead]


class TaskRead(BaseModel):
    task_id: str
    status: str


class ClassificationRead(BaseModel):
    document_id: UUID
    document_type: str
    confidence: float
    ctd_sections: list[str]
    rationale: str


class ClassificationUpdate(BaseModel):
    document_type: str
    classification_confidence: float | None = None


class EvidenceRead(BaseModel):
    id: UUID
    project_id: UUID
    document_id: UUID
    source_type: str
    source_id: UUID | None
    page: int | None
    field_name: str
    field_value: str
    unit: str | None
    raw_text: str | None
    confidence: float | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EvidenceUpdate(BaseModel):
    field_value: str | None = None
    unit: str | None = None
    raw_text: str | None = None
    confidence: float | None = None
    status: str | None = None


class StudyRecordRead(BaseModel):
    id: UUID
    project_id: UUID
    document_id: UUID
    study_title: str | None
    study_type: str | None
    species: str | None
    strain: str | None
    route: str | None
    dose_levels: list | None
    duration: str | None
    recovery_period: str | None
    group_size: str | None
    endpoints: list | None
    key_findings: list | None
    noael: str | None
    hnstd: str | None
    mtd: str | None
    exposure_parameters: dict | None
    evidence_ids: list | None
    review_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StudyRecordUpdate(BaseModel):
    study_title: str | None = None
    study_type: str | None = None
    species: str | None = None
    strain: str | None = None
    route: str | None = None
    dose_levels: list | None = None
    duration: str | None = None
    recovery_period: str | None = None
    group_size: str | None = None
    endpoints: list | None = None
    key_findings: list | None = None
    noael: str | None = None
    hnstd: str | None = None
    mtd: str | None = None
    exposure_parameters: dict | None = None
    evidence_ids: list | None = None
    review_status: str | None = None


class GeneratedSectionRead(BaseModel):
    id: UUID
    project_id: UUID
    section_number: str
    section_title: str
    content_json: dict
    status: str
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GeneratedSectionUpdate(BaseModel):
    content_json: dict | None = None
    status: str | None = None


class QaIssueRead(BaseModel):
    id: UUID
    project_id: UUID
    issue_type: str
    severity: str
    location: str | None
    description: str
    suggestion: str | None
    evidence_ids: list | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QaIssueUpdate(BaseModel):
    status: str | None = None


class ExportRequest(BaseModel):
    mode: str = "review_mode"
    section_numbers: list[str] | None = None


class ExportRead(BaseModel):
    export_id: str
    file_name: str
    download_url: str
