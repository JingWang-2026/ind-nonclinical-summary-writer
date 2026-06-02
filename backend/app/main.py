from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.documents import router as documents_router
from app.api.ctd import router as ctd_router
from app.api.projects import router as projects_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="IND Nonclinical Summary Writer API",
    version="0.3.0",
    description="Phase 0-3 backend for project workspaces, document upload, and parsing.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.backend_cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects_router)
app.include_router(documents_router)
app.include_router(ctd_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
