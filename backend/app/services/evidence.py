import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.domain import Document, DocumentChunk, DocumentTable, Evidence
from app.services.classification import classify_document
from app.services.documents import document_or_404


FIELD_PATTERNS: list[tuple[str, str, str | None]] = [
    ("noael", r"\bNOAEL\b[^.\n;:]*?(?:was|is|:|=)?\s*(?:considered to be\s*)?([0-9]+(?:\.[0-9]+)?\s*(?:mg/kg/day|mg/kg|mg/m2/day|mg/m2))", None),
    ("hnstd", r"\bHNSTD\b[^.\n;:]*?(?:was|is|:|=)?\s*([0-9]+(?:\.[0-9]+)?\s*(?:mg/kg/day|mg/kg|mg/m2/day|mg/m2))", None),
    ("mtd", r"\bMTD\b[^.\n;:]*?(?:was|is|:|=)?\s*([0-9]+(?:\.[0-9]+)?\s*(?:mg/kg/day|mg/kg|mg/m2/day|mg/m2))", None),
    ("cmax", r"\bCmax\b[^.\n;:]*?(?:was|is|:|=)?\s*([0-9]+(?:\.[0-9]+)?\s*(?:ng/mL|ug/mL|µg/mL|ng/ml|ug/ml))", None),
    ("auc", r"\bAUC(?:0-[a-z0-9]+)?\b[^.\n;:]*?(?:was|is|:|=)?\s*([0-9]+(?:\.[0-9]+)?\s*(?:ng.h/mL|ng·h/mL|ug.h/mL|µg.h/mL|ng\*h/mL))", None),
    ("group_size", r"([0-9]+\s*/\s*sex\s*/\s*group|[0-9]+\s*(?:animals|rats|mice|dogs|monkeys)\s*/\s*group)", None),
    ("study_duration", r"([0-9]+(?:-|\s*)?(?:day|days|week|weeks|month|months))\s+(?:repeat-dose|toxicity|study|dosing|treatment)", None),
]

SPECIES = ["rat", "rats", "mouse", "mice", "dog", "dogs", "monkey", "monkeys", "rabbit", "rabbits"]
STRAINS = ["Sprague-Dawley", "Wistar", "Beagle", "Cynomolgus", "BALB/c", "C57BL/6"]
ROUTES = [
    ("oral gavage", ["oral gavage", "gavage"]),
    ("oral", ["oral administration", "orally", "oral"]),
    ("intravenous", ["intravenous", " i.v.", " iv "]),
    ("subcutaneous", ["subcutaneous", " s.c.", " sc "]),
    ("intraperitoneal", ["intraperitoneal", " i.p.", " ip "]),
]


def extract_evidence(db: Session, document_id: uuid.UUID) -> list[Evidence]:
    document = document_or_404(db, document_id)
    if not document.document_type:
        classify_document(db, document_id)
        db.refresh(document)

    db.execute(delete(Evidence).where(Evidence.document_id == document.id))
    chunks = db.scalars(select(DocumentChunk).where(DocumentChunk.document_id == document.id).order_by(DocumentChunk.page, DocumentChunk.paragraph_index)).all()
    tables = db.scalars(select(DocumentTable).where(DocumentTable.document_id == document.id)).all()

    collected: list[Evidence] = []
    collected.extend(_extract_study_title(document, chunks))
    for chunk in chunks:
        collected.extend(_extract_from_text(document, chunk.text, "chunk", chunk.id, chunk.page))
    for table in tables:
        raw = table.raw_markdown or ""
        collected.extend(_extract_from_text(document, raw, "table", table.id, table.page))

    for evidence in _dedupe(collected):
        db.add(evidence)
    document.parse_status = "extracted"
    db.commit()
    return db.scalars(select(Evidence).where(Evidence.document_id == document.id).order_by(Evidence.field_name)).all()


def list_project_evidence(db: Session, project_id: uuid.UUID) -> list[Evidence]:
    return db.scalars(select(Evidence).where(Evidence.project_id == project_id).order_by(Evidence.created_at.desc())).all()


def update_evidence(db: Session, evidence_id: uuid.UUID, updates: dict) -> Evidence:
    evidence = db.get(Evidence, evidence_id)
    if evidence is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence not found")
    for key, value in updates.items():
        if value is not None:
            setattr(evidence, key, value)
    db.commit()
    db.refresh(evidence)
    return evidence


def confirm_all_project_evidence(db: Session, project_id: uuid.UUID) -> list[Evidence]:
    items = db.scalars(select(Evidence).where(Evidence.project_id == project_id, Evidence.status == "pending")).all()
    for item in items:
        item.status = "confirmed"
    db.commit()
    return list_project_evidence(db, project_id)


def _extract_study_title(document: Document, chunks: list[DocumentChunk]) -> list[Evidence]:
    if not chunks:
        return []
    title = chunks[0].section_title or chunks[0].text[:160] or document.file_name
    return [
        Evidence(
            project_id=document.project_id,
            document_id=document.id,
            source_type="chunk",
            source_id=chunks[0].id,
            page=chunks[0].page,
            field_name="study_title",
            field_value=title.strip(),
            raw_text=chunks[0].text,
            confidence=0.82,
        )
    ]


def _extract_from_text(document: Document, text: str, source_type: str, source_id: uuid.UUID, page: int | None) -> list[Evidence]:
    found: list[Evidence] = []
    lower = f" {text.lower()} "

    for species in SPECIES:
        if re.search(rf"\b{re.escape(species)}\b", lower):
            found.append(_ev(document, source_type, source_id, page, "species", _normalize_species(species), None, text, 0.82))
            break

    for strain in STRAINS:
        if strain.lower() in lower:
            found.append(_ev(document, source_type, source_id, page, "strain", strain, None, text, 0.82))
            break

    for route, signals in ROUTES:
        if any(signal in lower for signal in signals):
            found.append(_ev(document, source_type, source_id, page, "route", route, None, text, 0.82))
            break

    dose_values = _dose_values(text)
    if dose_values:
        found.append(_ev(document, source_type, source_id, page, "dose_levels", ", ".join(dose_values), _common_unit(dose_values), text, 0.86))

    for field_name, pattern, unit in FIELD_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value = " ".join(match.group(1).split())
            found.append(_ev(document, source_type, source_id, page, field_name, value, unit or _unit_from_value(value), text, 0.88))

    endpoints = _endpoint_hits(lower)
    if endpoints:
        found.append(_ev(document, source_type, source_id, page, "endpoints", ", ".join(endpoints), None, text, 0.72))

    if any(signal in lower for signal in ["decreased", "increase", "reversible", "mortality", "adverse", "lesion", "toxicity", "inhibition"]):
        sentence = _best_sentence(text)
        found.append(_ev(document, source_type, source_id, page, "key_findings", sentence, None, text, 0.68))

    return found


def _ev(document: Document, source_type: str, source_id: uuid.UUID, page: int | None, field_name: str, value: str, unit: str | None, raw_text: str, confidence: float) -> Evidence:
    return Evidence(
        project_id=document.project_id,
        document_id=document.id,
        source_type=source_type,
        source_id=source_id,
        page=page,
        field_name=field_name,
        field_value=value,
        unit=unit,
        raw_text=raw_text[:1200],
        confidence=confidence,
    )


def _dose_values(text: str) -> list[str]:
    values = re.findall(r"\b[0-9]+(?:\.[0-9]+)?\s*(?:mg/kg/day|mg/kg|mg/m2/day|mg/m2|µg/kg|ug/kg|ng/mL|ug/mL)\b", text, re.IGNORECASE)
    normalized: list[str] = []
    for value in values:
        clean = " ".join(value.split())
        if clean not in normalized:
            normalized.append(clean)
    return normalized[:8]


def _unit_from_value(value: str) -> str | None:
    match = re.search(r"(mg/kg/day|mg/kg|mg/m2/day|mg/m2|ng/mL|ug/mL|µg/mL|ng.h/mL|ng·h/mL|ug.h/mL)", value, re.IGNORECASE)
    return match.group(1) if match else None


def _common_unit(values: list[str]) -> str | None:
    units = {_unit_from_value(value) for value in values}
    units.discard(None)
    return units.pop() if len(units) == 1 else None


def _normalize_species(value: str) -> str:
    mapping = {"rats": "rat", "mice": "mouse", "dogs": "dog", "monkeys": "monkey", "rabbits": "rabbit"}
    return mapping.get(value.lower(), value.lower())


def _endpoint_hits(lower: str) -> list[str]:
    candidates = ["clinical observations", "body weight", "food consumption", "clinical pathology", "gross pathology", "histopathology", "toxicokinetics", "cmax", "auc", "tumor volume", "respiratory", "cardiovascular"]
    return [candidate for candidate in candidates if candidate in lower][:6]


def _best_sentence(text: str) -> str:
    sentences = re.split(r"(?<=[.;])\s+", text.strip())
    for sentence in sentences:
        if any(signal in sentence.lower() for signal in ["decreased", "increase", "reversible", "mortality", "adverse", "lesion", "toxicity", "inhibition"]):
            return sentence[:500]
    return text.strip()[:500]


def _dedupe(items: list[Evidence]) -> list[Evidence]:
    seen: set[tuple[str, str]] = set()
    output: list[Evidence] = []
    for item in items:
        key = (item.field_name, item.field_value.lower())
        if key not in seen:
            output.append(item)
            seen.add(key)
    return output

