import uuid
from pathlib import Path

from docx import Document as DocxDocument
from docx.enum.text import WD_BREAK
from docx.shared import Inches
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.domain import GeneratedSection, Project, QaIssue


def export_docx(db: Session, project_id: uuid.UUID, mode: str, section_numbers: list[str] | None = None) -> dict:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    query = select(GeneratedSection).where(GeneratedSection.project_id == project_id)
    if section_numbers:
        query = query.where(GeneratedSection.section_number.in_(section_numbers))
    sections = db.scalars(query.order_by(GeneratedSection.section_number)).all()
    if not sections:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No generated sections are available to export")

    doc = DocxDocument()
    doc.core_properties.title = f"{project.project_name} Nonclinical Summary"
    doc.add_heading(f"{project.project_name} Nonclinical Summary", level=0)
    doc.add_paragraph(f"Drug: {project.drug_name or '-'}")
    doc.add_paragraph(f"Target region: {project.target_region or '-'}")
    doc.add_paragraph(f"Export mode: {mode}")

    for section in sections:
        doc.add_heading(f"{section.section_number} {section.section_title}", level=1)
        for block in section.content_json.get("blocks", []):
            if block.get("type") == "heading":
                doc.add_heading(block.get("content", ""), level=min(int(block.get("level", 2)), 4))
            elif block.get("type") == "table":
                _add_table(doc, block.get("content") or {}, mode, block.get("evidence_ids") or [])
            else:
                paragraph = doc.add_paragraph(str(block.get("content") or ""))
                if mode == "review_mode" and block.get("evidence_ids"):
                    paragraph.add_run(f" [Evidence: {', '.join(block['evidence_ids'])}]").italic = True

    if mode == "review_mode":
        doc.add_page_break()
        doc.add_heading("QA Issue Appendix", level=1)
        issues = db.scalars(select(QaIssue).where(QaIssue.project_id == project_id).order_by(QaIssue.severity.desc())).all()
        if issues:
            table = doc.add_table(rows=1, cols=4)
            table.style = "Table Grid"
            for index, heading in enumerate(["Severity", "Type", "Location", "Description"]):
                table.cell(0, index).text = heading
            for issue in issues:
                row = table.add_row().cells
                row[0].text = issue.severity
                row[1].text = issue.issue_type
                row[2].text = issue.location or ""
                row[3].text = issue.description
        else:
            doc.add_paragraph("No QA issues are currently recorded.")

    export_id = str(uuid.uuid4())
    file_name = f"{project.project_name.replace(' ', '_')}_{mode}_{export_id[:8]}.docx"
    export_dir = get_settings().storage_dir.parent / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    output_path = export_dir / file_name
    doc.save(output_path)
    return {"export_id": output_path.stem, "file_name": file_name, "path": str(output_path), "download_url": f"/api/exports/{output_path.stem}/download"}


def export_path(export_id: str) -> Path:
    export_dir = get_settings().storage_dir.parent / "exports"
    matches = list(export_dir.glob(f"{export_id}.docx"))
    if not matches:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Export not found")
    return matches[0]


def _add_table(doc: DocxDocument, content: dict, mode: str, evidence_ids: list[str]) -> None:
    columns = content.get("columns") or []
    rows = content.get("rows") or []
    table = doc.add_table(rows=1, cols=max(1, len(columns)))
    table.style = "Table Grid"
    table.autofit = True
    for index, column in enumerate(columns or ["Value"]):
        table.cell(0, index).text = str(column)
    for row_values in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row_values[: len(cells)]):
            cells[index].text = str(value)
    if mode == "review_mode" and evidence_ids:
        doc.add_paragraph(f"Evidence: {', '.join(evidence_ids)}")

