import uuid

from redis import Redis
from rq import Queue

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.documents import parse_and_store_document


def enqueue_parse_document(document_id: uuid.UUID) -> dict[str, str]:
    settings = get_settings()
    if settings.task_mode == "sync":
        with SessionLocal() as db:
            parse_and_store_document(db, document_id)
        return {"task_id": str(document_id), "status": "success"}

    queue = Queue("ind-writer", connection=Redis.from_url(settings.redis_url))
    job = queue.enqueue(parse_document_job, str(document_id), job_timeout=600)
    return {"task_id": job.id, "status": "queued"}


def parse_document_job(document_id: str) -> None:
    with SessionLocal() as db:
        parse_and_store_document(db, uuid.UUID(document_id))

