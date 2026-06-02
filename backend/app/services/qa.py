import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.domain import Evidence, GeneratedSection, QaIssue, StudyRecord


KEY_NUMERIC_PATTERN = re.compile(r"\b(?:NOAEL|HNSTD|MTD|AUC|Cmax|[0-9]+(?:\.[0-9]+)?\s*(?:mg/kg/day|mg/kg|mg/m2|ng/mL|week|weeks|day|days))\b", re.IGNORECASE)
UNSUPPORTED_CLAIMS = ["well tolerated", "safe", "no safety concern", "supports clinical use", "demonstrated safety", "safety良好", "安全性良好"]


def run_qa(db: Session, project_id: uuid.UUID) -> list[QaIssue]:
    db.execute(delete(QaIssue).where(QaIssue.project_id == project_id))
    issues: list[QaIssue] = []
    sections = db.scalars(select(GeneratedSection).where(GeneratedSection.project_id == project_id)).all()
    evidence = db.scalars(select(Evidence).where(Evidence.project_id == project_id)).all()
    studies = db.scalars(select(StudyRecord).where(StudyRecord.project_id == project_id)).all()

    evidence_by_id = {str(item.id): item for item in evidence}
    for section in sections:
        for block in section.content_json.get("blocks", []):
            location = f"{section.section_number} {block.get('block_id')}"
            content = _block_text(block)
            evidence_ids = block.get("evidence_ids") or []
            if KEY_NUMERIC_PATTERN.search(content) and not evidence_ids:
                issues.append(_issue(project_id, "missing_evidence", "high", location, "Block contains a key number or regulated term but has no evidence IDs.", "Attach confirmed evidence or remove the unsupported detail.", []))
            unconfirmed = [eid for eid in evidence_ids if evidence_by_id.get(str(eid)) and evidence_by_id[str(eid)].status not in {"confirmed", "corrected"}]
            if unconfirmed:
                issues.append(_issue(project_id, "unconfirmed_field_used", "high", location, "Generated content references evidence that is not confirmed or corrected.", "Confirm, correct, or remove the referenced evidence.", unconfirmed))
            lower = content.lower()
            for claim in UNSUPPORTED_CLAIMS:
                if claim.lower() in lower and not evidence_ids:
                    issues.append(_issue(project_id, "unsupported_claim", "high", location, f"Unsupported high-risk phrase detected: {claim}.", "Use conservative factual wording and attach evidence.", evidence_ids))
            if "demonstrated safety" in lower or "安全性良好" in lower:
                issues.append(_issue(project_id, "overstatement", "medium", location, "Potential overstatement of nonclinical safety.", "Replace with a source-grounded factual observation.", evidence_ids))

    issues.extend(_numeric_conflicts(project_id, evidence))
    issues.extend(_unit_conflicts(project_id, evidence))
    issues.extend(_noael_conflicts(project_id, studies))

    db.add_all(issues)
    db.commit()
    return list_qa_issues(db, project_id)


def list_qa_issues(db: Session, project_id: uuid.UUID) -> list[QaIssue]:
    return db.scalars(select(QaIssue).where(QaIssue.project_id == project_id).order_by(QaIssue.severity.desc(), QaIssue.created_at.desc())).all()


def update_qa_issue(db: Session, issue_id: uuid.UUID, status_value: str | None) -> QaIssue:
    issue = db.get(QaIssue, issue_id)
    if issue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="QA issue not found")
    if status_value:
        issue.status = status_value
    db.commit()
    db.refresh(issue)
    return issue


def _numeric_conflicts(project_id: uuid.UUID, evidence: list[Evidence]) -> list[QaIssue]:
    issues: list[QaIssue] = []
    grouped: dict[tuple[str, uuid.UUID], set[str]] = {}
    ids: dict[tuple[str, uuid.UUID], list[str]] = {}
    for item in evidence:
        if item.status not in {"confirmed", "corrected"}:
            continue
        key = (item.field_name, item.document_id)
        grouped.setdefault(key, set()).add(item.field_value)
        ids.setdefault(key, []).append(str(item.id))
    for (field_name, document_id), values in grouped.items():
        if field_name in {"noael", "cmax", "auc", "group_size"} and len(values) > 1:
            issues.append(_issue(project_id, "numeric_conflict", "medium", f"document {document_id}", f"Confirmed field {field_name} has multiple values: {', '.join(sorted(values))}.", "Resolve the conflicting evidence values.", ids[(field_name, document_id)]))
    return issues


def _unit_conflicts(project_id: uuid.UUID, evidence: list[Evidence]) -> list[QaIssue]:
    units = {item.unit for item in evidence if item.field_name == "dose_levels" and item.status in {"confirmed", "corrected"} and item.unit}
    if len(units) > 1:
        return [_issue(project_id, "unit_conflict", "medium", "project evidence", f"Dose levels use multiple units: {', '.join(sorted(units))}.", "Normalize or document conversion logic before finalization.", [])]
    return []


def _noael_conflicts(project_id: uuid.UUID, studies: list[StudyRecord]) -> list[QaIssue]:
    grouped: dict[str, set[str]] = {}
    ids: dict[str, list[str]] = {}
    for study in studies:
        if study.noael:
            key = study.study_title or str(study.document_id)
            grouped.setdefault(key, set()).add(study.noael)
            ids.setdefault(key, []).extend(study.evidence_ids or [])
    return [
        _issue(project_id, "noael_conflict", "high", key, f"Study has conflicting NOAEL values: {', '.join(sorted(values))}.", "Reconcile the study record and generated sections.", ids[key])
        for key, values in grouped.items()
        if len(values) > 1
    ]


def _block_text(block: dict) -> str:
    if block.get("type") == "table":
        content = block.get("content") or {}
        rows = content.get("rows") or []
        return " ".join(" ".join(str(cell) for cell in row) for row in rows)
    return str(block.get("content") or "")


def _issue(project_id: uuid.UUID, issue_type: str, severity: str, location: str, description: str, suggestion: str, evidence_ids: list[str]) -> QaIssue:
    return QaIssue(project_id=project_id, issue_type=issue_type, severity=severity, location=location, description=description, suggestion=suggestion, evidence_ids=evidence_ids, status="open")

