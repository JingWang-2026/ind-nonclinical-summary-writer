import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.domain import Document, DocumentChunk, DocumentTable
from app.services.documents import document_or_404


CTD_MAPPING = {
    "primary_pharmacodynamics": ["2.4", "2.6.2", "2.6.3"],
    "secondary_pharmacodynamics": ["2.4", "2.6.2", "2.6.3"],
    "safety_pharmacology": ["2.4", "2.6.2", "2.6.3"],
    "pk": ["2.4", "2.6.4", "2.6.5"],
    "tk": ["2.4", "2.6.4", "2.6.5"],
    "single_dose_toxicity": ["2.4", "2.6.6", "2.6.7"],
    "repeat_dose_toxicity": ["2.4", "2.6.6", "2.6.7"],
    "genotoxicity": ["2.4", "2.6.6", "2.6.7"],
    "reproductive_toxicity": ["2.4", "2.6.6", "2.6.7"],
    "local_tolerance": ["2.4", "2.6.6", "2.6.7"],
    "immunotoxicity": ["2.4", "2.6.6", "2.6.7"],
    "other_toxicity": ["2.4", "2.6.6", "2.6.7"],
    "unknown": [],
}


RULES: list[tuple[str, list[str]]] = [
    ("repeat_dose_toxicity", ["repeat-dose", "repeated dose", "repeated-dose", "4-week", "13-week", "noael", "toxicology"]),
    ("single_dose_toxicity", ["single-dose", "acute toxicity", "maximum tolerated dose", "mtd"]),
    ("genotoxicity", ["ames", "micronucleus", "chromosomal aberration", "genotoxicity"]),
    ("local_tolerance", ["local tolerance", "injection site", "irritation"]),
    ("safety_pharmacology", ["safety pharmacology", "hERG", "respiratory", "cns", "cardiovascular"]),
    ("tk", ["toxicokinetic", "toxicokinetics", "tk parameter"]),
    ("pk", ["pharmacokinetic", "pharmacokinetics", "cmax", "auc", "tmax", "half-life"]),
    ("primary_pharmacodynamics", ["pharmacodynamic", "efficacy", "tumor growth", "inhibition", "primary pharmacology"]),
]


def classify_document(db: Session, document_id: uuid.UUID) -> dict:
    document = document_or_404(db, document_id)
    text = _document_text(db, document)
    document_type, hits = _classify_text(text)
    confidence = min(0.95, 0.55 + 0.08 * len(hits)) if hits else 0.25
    document.document_type = document_type
    document.classification_confidence = confidence
    if document.parse_status == "parsed":
        document.parse_status = "classified"
    db.commit()
    return {
        "document_id": document.id,
        "document_type": document_type,
        "confidence": confidence,
        "ctd_sections": CTD_MAPPING[document_type],
        "rationale": f"Matched signals: {', '.join(hits[:8])}" if hits else "No strong rule-based signal was detected.",
    }


def update_classification(db: Session, document_id: uuid.UUID, document_type: str, confidence: float | None = None) -> dict:
    document = document_or_404(db, document_id)
    document.document_type = document_type
    document.classification_confidence = confidence if confidence is not None else 1.0
    document.parse_status = "classified" if document.parse_status in {"parsed", "uploaded"} else document.parse_status
    db.commit()
    return {
        "document_id": document.id,
        "document_type": document.document_type or "unknown",
        "confidence": document.classification_confidence or 0,
        "ctd_sections": CTD_MAPPING.get(document.document_type or "unknown", []),
        "rationale": "Manually overridden by user.",
    }


def ctd_sections_for(document_type: str | None) -> list[str]:
    return CTD_MAPPING.get(document_type or "unknown", [])


def _document_text(db: Session, document: Document) -> str:
    chunks = db.scalars(select(DocumentChunk).where(DocumentChunk.document_id == document.id).limit(30)).all()
    tables = db.scalars(select(DocumentTable).where(DocumentTable.document_id == document.id).limit(10)).all()
    parts = [document.file_name]
    parts.extend(chunk.text for chunk in chunks)
    parts.extend(table.caption or "" for table in tables)
    parts.extend(table.raw_markdown or "" for table in tables)
    return "\n".join(parts).lower()


def _classify_text(text: str) -> tuple[str, list[str]]:
    best_type = "unknown"
    best_hits: list[str] = []
    for document_type, keywords in RULES:
        hits = [keyword for keyword in keywords if keyword.lower() in text]
        if len(hits) > len(best_hits):
            best_type = document_type
            best_hits = hits
    return best_type, best_hits

