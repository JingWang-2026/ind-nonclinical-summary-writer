import os
from io import BytesIO
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_app.db"
os.environ["TASK_MODE"] = "sync"
os.environ["STORAGE_DIR"] = "./test_uploads"

from docx import Document as DocxDocument  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.session import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


client = TestClient(app)


def setup_module() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    Path("./test_uploads").mkdir(exist_ok=True)


def teardown_module() -> None:
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    for file in Path("./test_uploads").glob("*"):
        file.unlink()
    Path("./test_uploads").rmdir()
    if Path("./exports").exists():
        for file in Path("./exports").glob("*"):
            file.unlink()
        Path("./exports").rmdir()
    Path("./test_app.db").unlink(missing_ok=True)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_project_upload_docx_and_parse() -> None:
    project_response = client.post(
        "/api/projects",
        json={
            "project_name": "ABC-001 IND",
            "drug_name": "ABC-001",
            "indication": "advanced solid tumors",
            "drug_type": "small molecule",
            "route": "oral",
            "dosage_form": "tablet",
            "target_region": "NMPA",
            "language": "zh-CN",
        },
    )
    assert project_response.status_code == 201
    project = project_response.json()

    file_bytes = build_docx()
    upload_response = client.post(
        f"/api/projects/{project['id']}/documents",
        files={"file": ("repeat-dose-toxicity.docx", file_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert upload_response.status_code == 201
    uploaded = upload_response.json()
    assert uploaded["parse_status"] == "uploaded"

    parse_response = client.post(f"/api/documents/{uploaded['id']}/parse")
    assert parse_response.status_code == 200
    assert parse_response.json()["status"] == "success"

    parsed_response = client.get(f"/api/documents/{uploaded['id']}/parsed")
    assert parsed_response.status_code == 200
    parsed = parsed_response.json()
    assert parsed["document"]["parse_status"] == "parsed"
    assert parsed["document"]["chunk_count"] >= 2
    assert parsed["document"]["table_count"] == 1
    assert "NOAEL" in parsed["chunks"][-1]["text"]

    classify_response = client.post(f"/api/documents/{uploaded['id']}/classify")
    assert classify_response.status_code == 200
    assert classify_response.json()["document_type"] == "repeat_dose_toxicity"

    evidence_response = client.post(f"/api/documents/{uploaded['id']}/extract")
    assert evidence_response.status_code == 200
    evidence = evidence_response.json()
    assert any(item["field_name"] == "noael" and item["field_value"] == "30 mg/kg/day" for item in evidence)

    confirm_response = client.post(f"/api/projects/{project['id']}/evidence/confirm-all")
    assert confirm_response.status_code == 200

    study_response = client.post(f"/api/projects/{project['id']}/study-records/build")
    assert study_response.status_code == 200
    studies = study_response.json()
    assert studies[0]["noael"] == "30 mg/kg/day"

    sections_response = client.post(f"/api/projects/{project['id']}/sections/generate")
    assert sections_response.status_code == 200
    sections = sections_response.json()
    assert any(section["section_number"] == "2.6.7" for section in sections)

    qa_response = client.post(f"/api/projects/{project['id']}/qa/run")
    assert qa_response.status_code == 200

    export_response = client.post(f"/api/projects/{project['id']}/export/docx", json={"mode": "review_mode"})
    assert export_response.status_code == 201
    export_data = export_response.json()
    assert export_data["file_name"].endswith(".docx")


def build_docx() -> BytesIO:
    doc = DocxDocument()
    doc.add_heading("4-week repeat-dose toxicity study in rats", level=1)
    doc.add_paragraph("Sprague-Dawley rats received oral gavage dosing at 0, 10, 30, and 100 mg/kg/day.")
    doc.add_paragraph("The NOAEL was considered to be 30 mg/kg/day under the conditions of the study.")
    table = doc.add_table(rows=2, cols=3)
    table.cell(0, 0).text = "Group"
    table.cell(0, 1).text = "Dose"
    table.cell(0, 2).text = "Animals"
    table.cell(1, 0).text = "High dose"
    table.cell(1, 1).text = "100 mg/kg/day"
    table.cell(1, 2).text = "10/sex/group"
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
