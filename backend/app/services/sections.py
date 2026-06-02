import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.domain import GeneratedSection, Project, StudyRecord


SECTION_TITLES = {
    "2.4": "Nonclinical Overview",
    "2.6.1": "Introduction",
    "2.6.2": "Pharmacology Written Summary",
    "2.6.3": "Pharmacology Tabulated Summary",
    "2.6.4": "Pharmacokinetics Written Summary",
    "2.6.5": "Pharmacokinetics Tabulated Summary",
    "2.6.6": "Toxicology Written Summary",
    "2.6.7": "Toxicology Tabulated Summary",
}


PHARM_TYPES = {"primary_pharmacodynamics", "secondary_pharmacodynamics", "safety_pharmacology"}
PK_TYPES = {"pk", "tk"}
TOX_TYPES = {"single_dose_toxicity", "repeat_dose_toxicity", "genotoxicity", "reproductive_toxicity", "local_tolerance", "immunotoxicity", "other_toxicity"}


def generate_sections(db: Session, project_id: uuid.UUID) -> list[GeneratedSection]:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    studies = db.scalars(select(StudyRecord).where(StudyRecord.project_id == project_id)).all()
    db.execute(delete(GeneratedSection).where(GeneratedSection.project_id == project_id))
    sections = [
        _section(project_id, "2.6.1", _introduction(project, studies)),
        _section(project_id, "2.6.2", _written_summary("2.6.2", "Pharmacology", _filter(studies, PHARM_TYPES))),
        _section(project_id, "2.6.3", _tabulated_summary("2.6.3", "Pharmacology", _filter(studies, PHARM_TYPES))),
        _section(project_id, "2.6.4", _written_summary("2.6.4", "Pharmacokinetics", _filter(studies, PK_TYPES))),
        _section(project_id, "2.6.5", _tabulated_summary("2.6.5", "Pharmacokinetics", _filter(studies, PK_TYPES))),
        _section(project_id, "2.6.6", _written_summary("2.6.6", "Toxicology", _filter(studies, TOX_TYPES))),
        _section(project_id, "2.6.7", _tabulated_summary("2.6.7", "Toxicology", _filter(studies, TOX_TYPES))),
        _section(project_id, "2.4", _overview(project, studies)),
    ]
    db.add_all(sections)
    db.commit()
    return list_sections(db, project_id)


def list_sections(db: Session, project_id: uuid.UUID) -> list[GeneratedSection]:
    return db.scalars(select(GeneratedSection).where(GeneratedSection.project_id == project_id).order_by(GeneratedSection.section_number)).all()


def update_section(db: Session, section_id: uuid.UUID, updates: dict) -> GeneratedSection:
    section = db.get(GeneratedSection, section_id)
    if section is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")
    if updates.get("content_json") is not None:
        section.content_json = updates["content_json"]
        section.version += 1
    if updates.get("status") is not None:
        section.status = updates["status"]
    db.commit()
    db.refresh(section)
    return section


def _section(project_id: uuid.UUID, number: str, content_json: dict) -> GeneratedSection:
    return GeneratedSection(project_id=project_id, section_number=number, section_title=SECTION_TITLES[number], content_json=content_json)


def _introduction(project: Project, studies: list[StudyRecord]) -> dict:
    evidence_ids = _evidence_ids(studies)
    content = f"This nonclinical summary describes studies supporting {project.drug_name or project.project_name}."
    if project.route:
        content += f" The intended route is {project.route}."
    return _blocks("2.6.1", "Introduction", [{"type": "paragraph", "content": content, "evidence_ids": evidence_ids[:6], "risk_flags": []}])


def _written_summary(number: str, label: str, studies: list[StudyRecord]) -> dict:
    blocks = [{"type": "heading", "level": 2, "content": label}]
    if not studies:
        blocks.append({"type": "paragraph", "content": f"No confirmed {label.lower()} study records are available.", "evidence_ids": [], "risk_flags": ["missing_section"]})
        return _blocks(number, SECTION_TITLES[number], blocks)
    for study in studies:
        facts = [study.study_title or "A nonclinical study"]
        if study.species:
            facts.append(f"was conducted in {study.species}")
        if study.route:
            facts.append(f"using {study.route} administration")
        if study.dose_levels:
            facts.append(f"at dose levels of {', '.join(study.dose_levels)}")
        if study.duration:
            facts.append(f"for {study.duration}")
        sentence = " ".join(facts).strip() + "."
        if study.noael:
            sentence += f" The NOAEL was {study.noael}."
        if study.key_findings:
            sentence += f" Key findings included {', '.join(study.key_findings[:2])}."
        blocks.append({"type": "paragraph", "content": sentence, "evidence_ids": study.evidence_ids or [], "risk_flags": []})
    return _blocks(number, SECTION_TITLES[number], blocks)


def _tabulated_summary(number: str, label: str, studies: list[StudyRecord]) -> dict:
    columns_by_label = {
        "Pharmacology": ["Study Type", "Study Title", "Species / Model", "Dose / Concentration", "Route", "Duration", "Endpoints", "Key Findings", "Conclusion", "Report ID"],
        "Pharmacokinetics": ["Study Type", "Species", "Route", "Dose Levels", "Cmax", "AUC", "Key Findings", "Report ID"],
        "Toxicology": ["Study Type", "Species / Strain", "Route", "Dose Levels", "Duration", "Group Size", "Recovery Period", "Key Findings", "NOAEL / HNSTD / MTD", "TK Included", "Report ID"],
    }
    rows = []
    for study in studies:
        exposure = study.exposure_parameters or {}
        rows.append(
            [
                study.study_type or "",
                study.study_title or "",
                " / ".join(part for part in [study.species, study.strain] if part),
                ", ".join(study.dose_levels or []),
                study.route or "",
                study.duration or "",
                ", ".join(study.endpoints or []),
                ", ".join(study.key_findings or []),
                study.noael or study.hnstd or study.mtd or "",
                "Yes" if exposure.get("cmax") or exposure.get("auc") else "No",
                str(study.document_id),
            ][: len(columns_by_label[label])]
        )
    return _blocks(
        number,
        SECTION_TITLES[number],
        [{"type": "table", "content": {"columns": columns_by_label[label], "rows": rows}, "evidence_ids": _evidence_ids(studies), "risk_flags": []}],
    )


def _overview(project: Project, studies: list[StudyRecord]) -> dict:
    blocks = [{"type": "heading", "level": 2, "content": "Overall Nonclinical Assessment"}]
    if not studies:
        blocks.append({"type": "paragraph", "content": "No confirmed study records are available for the nonclinical overview.", "evidence_ids": [], "risk_flags": ["missing_section"]})
        return _blocks("2.4", SECTION_TITLES["2.4"], blocks)
    categories = [
        ("pharmacology", _filter(studies, PHARM_TYPES)),
        ("pharmacokinetic", _filter(studies, PK_TYPES)),
        ("toxicology", _filter(studies, TOX_TYPES)),
    ]
    for label, subset in categories:
        if subset:
            blocks.append(
                {
                    "type": "paragraph",
                    "content": f"The {label} package includes {len(subset)} confirmed study record(s). Key results are summarized conservatively and should be reviewed against the source evidence before finalization.",
                    "evidence_ids": _evidence_ids(subset),
                    "risk_flags": [],
                }
            )
    noaels = [study.noael for study in studies if study.noael]
    if noaels:
        blocks.append({"type": "paragraph", "content": f"Reported NOAEL values include {', '.join(noaels)}.", "evidence_ids": _evidence_ids([s for s in studies if s.noael]), "risk_flags": []})
    blocks.append(
        {
            "type": "paragraph",
            "content": "This draft does not independently establish clinical starting dose, safety margin, or regulatory adequacy; those conclusions require medical writing and nonclinical expert review.",
            "evidence_ids": _evidence_ids(studies)[:6],
            "risk_flags": ["conservative_claim"],
        }
    )
    return _blocks("2.4", SECTION_TITLES["2.4"], blocks)


def _blocks(number: str, title: str, blocks: list[dict]) -> dict:
    return {
        "section_number": number,
        "section_title": title,
        "blocks": [
            {"block_id": f"block_{index:03d}", **block}
            for index, block in enumerate(blocks, start=1)
        ],
    }


def _filter(studies: list[StudyRecord], types: set[str]) -> list[StudyRecord]:
    return [study for study in studies if (study.study_type or "") in types]


def _evidence_ids(studies: list[StudyRecord]) -> list[str]:
    ids: list[str] = []
    for study in studies:
        for evidence_id in study.evidence_ids or []:
            if evidence_id not in ids:
                ids.append(evidence_id)
    return ids

