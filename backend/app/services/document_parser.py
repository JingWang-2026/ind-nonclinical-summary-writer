from dataclasses import dataclass, field
from pathlib import Path

import fitz
import openpyxl
import pdfplumber
from docx import Document as DocxDocument


SUPPORTED_TYPES = {".docx", ".pdf", ".xlsx"}


@dataclass
class ParsedChunk:
    text: str
    section_title: str | None = None
    page: int | None = None
    paragraph_index: int | None = None
    token_count: int | None = None


@dataclass
class ParsedTable:
    caption: str | None = None
    page: int | None = None
    rows: list[list[str]] = field(default_factory=list)
    raw_markdown: str | None = None


@dataclass
class ParsedDocument:
    chunks: list[ParsedChunk] = field(default_factory=list)
    tables: list[ParsedTable] = field(default_factory=list)


def parse_document_file(path: Path) -> ParsedDocument:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return parse_docx(path)
    if suffix == ".pdf":
        return parse_pdf(path)
    if suffix == ".xlsx":
        return parse_xlsx(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def parse_docx(path: Path) -> ParsedDocument:
    doc = DocxDocument(str(path))
    parsed = ParsedDocument()
    current_section: str | None = None

    for index, paragraph in enumerate(doc.paragraphs):
        text = paragraph.text.strip()
        if not text:
            continue
        style_name = paragraph.style.name.lower() if paragraph.style else ""
        if "heading" in style_name or len(text) <= 120 and text.endswith(":"):
            current_section = text.rstrip(":")
        parsed.chunks.append(
            ParsedChunk(
                text=text,
                section_title=current_section,
                paragraph_index=index,
                token_count=_estimate_tokens(text),
            )
        )

    for index, table in enumerate(doc.tables, start=1):
        rows = [[_cell_text(cell.text) for cell in row.cells] for row in table.rows]
        parsed.tables.append(
            ParsedTable(
                caption=f"DOCX Table {index}",
                rows=rows,
                raw_markdown=_rows_to_markdown(rows),
            )
        )
    return parsed


def parse_pdf(path: Path) -> ParsedDocument:
    parsed = ParsedDocument()
    with fitz.open(path) as doc:
        for page_index, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if not text:
                continue
            for chunk_index, text_chunk in enumerate(_split_text(text), start=1):
                parsed.chunks.append(
                    ParsedChunk(
                        text=text_chunk,
                        page=page_index,
                        paragraph_index=chunk_index,
                        token_count=_estimate_tokens(text_chunk),
                    )
                )

    with pdfplumber.open(path) as pdf:
        for page_index, page in enumerate(pdf.pages, start=1):
            for table_index, table in enumerate(page.extract_tables() or [], start=1):
                rows = [[_cell_text(cell) for cell in row] for row in table if row]
                if rows:
                    parsed.tables.append(
                        ParsedTable(
                            caption=f"PDF page {page_index} table {table_index}",
                            page=page_index,
                            rows=rows,
                            raw_markdown=_rows_to_markdown(rows),
                        )
                    )
    return parsed


def parse_xlsx(path: Path) -> ParsedDocument:
    parsed = ParsedDocument()
    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    for sheet in workbook.worksheets:
        rows: list[list[str]] = []
        for row in sheet.iter_rows(values_only=True):
            values = [_cell_text(value) for value in row]
            if any(values):
                rows.append(values)
        if rows:
            parsed.tables.append(
                ParsedTable(
                    caption=f"Sheet: {sheet.title}",
                    rows=rows,
                    raw_markdown=_rows_to_markdown(rows),
                )
            )
            summary = f"Worksheet {sheet.title} contains {len(rows)} populated rows and {max(len(r) for r in rows)} columns."
            parsed.chunks.append(
                ParsedChunk(
                    text=summary,
                    section_title=sheet.title,
                    paragraph_index=1,
                    token_count=_estimate_tokens(summary),
                )
            )
    return parsed


def _split_text(text: str, max_chars: int = 1800) -> list[str]:
    paragraphs = [part.strip() for part in text.splitlines() if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n{paragraph}".strip()
        if len(candidate) > max_chars and current:
            chunks.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def _rows_to_markdown(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    normalized = [row + [""] * (width - len(row)) for row in rows]
    header = normalized[0]
    separator = ["---"] * width
    body = normalized[1:]
    lines = [_md_row(header), _md_row(separator)]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _md_row(row: list[str]) -> str:
    return "| " + " | ".join(value.replace("\n", " ") for value in row) + " |"


def _cell_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _estimate_tokens(text: str) -> int:
    return max(1, len(text.split()))

