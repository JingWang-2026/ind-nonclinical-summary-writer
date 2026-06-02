# IND Nonclinical Summary Writer V1

V1 implementation for the IND Module 2 nonclinical summary workspace.

Implemented scope:

- Phase 0: monorepo, Docker Compose, FastAPI backend, Next.js frontend, PostgreSQL, Redis, RQ worker, env sample, README.
- Phase 1: SQLAlchemy models, Pydantic schemas, Alembic migration, project CRUD, document metadata CRUD surface.
- Phase 2: local file upload for `.docx`, `.pdf`, `.xlsx`, document library UI, delete flow.
- Phase 3: parser service for DOCX paragraphs/tables, PDF text/basic tables, XLSX sheet tables, async parse task entry point.
- Phase 4: rule-based report classification and CTD mapping with manual override API.
- Phase 5: evidence extraction into traceable field records with source chunk/table, page, raw text, confidence, and review status.
- Phase 6: StudyRecord aggregation from confirmed/corrected evidence.
- Phase 7-9: CTD 2.4 and 2.6 structured JSON block generation, including written and tabulated summaries.
- Phase 10: rule-based QA for missing evidence, unconfirmed evidence use, numeric/unit/NOAEL conflicts, unsupported claims, and overstatement.
- Phase 11: Word `.docx` export in review and clean modes.
- Phase 12: mock-flow backend test covering upload through export.

## Repository Layout

```text
backend/   FastAPI, SQLAlchemy, Alembic, parser services, worker, tests
frontend/  Next.js app router UI for projects and document library
storage/   Local uploaded file storage mounted into backend and worker
```

## Run With Docker

```bash
copy .env.example .env
docker compose up --build
```

Services:

- Frontend: http://localhost:3000/projects
- Backend: http://localhost:8000
- Health: http://localhost:8000/health
- Swagger: http://localhost:8000/docs

The backend container runs `alembic upgrade head` before starting.

## Run Locally

Backend:

```bash
cd backend
set DATABASE_URL=sqlite:///./app.db
set TASK_MODE=sync
set STORAGE_DIR=../storage/uploads
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev -- --hostname 127.0.0.1 --port 3000
```

## Test

Backend:

```bash
cd backend
pytest
```

Frontend:

```bash
cd frontend
npm run build
```

## Current Limits

- Classification and extraction are deterministic rule-based implementations. They are designed as a safe local baseline and integration seam for later LLM structured output.
- Generated CTD text is conservative template output from StudyRecord data, not a finished medical writing draft.
- The worker can run through Redis/RQ in Docker, while local development defaults cleanly to synchronous tasks with `TASK_MODE=sync`.
- PDF table extraction is basic and depends on `pdfplumber`; scanned PDFs and OCR are intentionally deferred.
- `document_chunks.embedding` is stored as JSON in the ORM for local compatibility. PostgreSQL uses the pgvector image and the schema is ready for a later embedding migration.

## Next Phase

The strongest next increment is replacing the deterministic extraction/generation internals with LLM structured output while preserving the current evidence schema, review states, and QA gates.
