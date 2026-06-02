"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-06-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def json_type():
    bind = op.get_bind()
    return postgresql.JSONB() if bind.dialect.name == "postgresql" else sa.JSON()


def uuid_type():
    bind = op.get_bind()
    return postgresql.UUID(as_uuid=True) if bind.dialect.name == "postgresql" else sa.String(36)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    uid = uuid_type()
    js = json_type()

    op.create_table(
        "projects",
        sa.Column("id", uid, primary_key=True),
        sa.Column("project_name", sa.Text(), nullable=False),
        sa.Column("drug_name", sa.Text()),
        sa.Column("indication", sa.Text()),
        sa.Column("drug_type", sa.Text()),
        sa.Column("route", sa.Text()),
        sa.Column("dosage_form", sa.Text()),
        sa.Column("target_region", sa.Text()),
        sa.Column("language", sa.String(20), nullable=False, server_default="zh-CN"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "documents",
        sa.Column("id", uid, primary_key=True),
        sa.Column("project_id", uid, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_name", sa.Text(), nullable=False),
        sa.Column("file_type", sa.String(20), nullable=False),
        sa.Column("storage_path", sa.Text(), nullable=False),
        sa.Column("document_type", sa.Text()),
        sa.Column("parse_status", sa.String(40), nullable=False, server_default="uploaded"),
        sa.Column("classification_confidence", sa.Float()),
        sa.Column("parse_error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "document_chunks",
        sa.Column("id", uid, primary_key=True),
        sa.Column("document_id", uid, sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section_title", sa.Text()),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("page", sa.Integer()),
        sa.Column("paragraph_index", sa.Integer()),
        sa.Column("token_count", sa.Integer()),
        sa.Column("embedding", js),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "document_tables",
        sa.Column("id", uid, primary_key=True),
        sa.Column("document_id", uid, sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("caption", sa.Text()),
        sa.Column("page", sa.Integer()),
        sa.Column("raw_markdown", sa.Text()),
        sa.Column("table_json", js),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "evidence",
        sa.Column("id", uid, primary_key=True),
        sa.Column("project_id", uid, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_id", uid, sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_type", sa.String(40), nullable=False),
        sa.Column("source_id", uid),
        sa.Column("page", sa.Integer()),
        sa.Column("field_name", sa.Text(), nullable=False),
        sa.Column("field_value", sa.Text(), nullable=False),
        sa.Column("unit", sa.Text()),
        sa.Column("raw_text", sa.Text()),
        sa.Column("confidence", sa.Float()),
        sa.Column("status", sa.String(40), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "study_records",
        sa.Column("id", uid, primary_key=True),
        sa.Column("project_id", uid, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_id", uid, sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("study_title", sa.Text()),
        sa.Column("study_type", sa.Text()),
        sa.Column("species", sa.Text()),
        sa.Column("strain", sa.Text()),
        sa.Column("route", sa.Text()),
        sa.Column("dose_levels", js),
        sa.Column("duration", sa.Text()),
        sa.Column("recovery_period", sa.Text()),
        sa.Column("group_size", sa.Text()),
        sa.Column("endpoints", js),
        sa.Column("key_findings", js),
        sa.Column("noael", sa.Text()),
        sa.Column("hnstd", sa.Text()),
        sa.Column("mtd", sa.Text()),
        sa.Column("exposure_parameters", js),
        sa.Column("evidence_ids", js),
        sa.Column("review_status", sa.String(40), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "generated_sections",
        sa.Column("id", uid, primary_key=True),
        sa.Column("project_id", uid, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section_number", sa.String(20), nullable=False),
        sa.Column("section_title", sa.Text(), nullable=False),
        sa.Column("content_json", js, nullable=False),
        sa.Column("status", sa.String(40), nullable=False, server_default="draft"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "qa_issues",
        sa.Column("id", uid, primary_key=True),
        sa.Column("project_id", uid, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("issue_type", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("location", sa.Text()),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("suggestion", sa.Text()),
        sa.Column("evidence_ids", js),
        sa.Column("status", sa.String(40), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("qa_issues")
    op.drop_table("generated_sections")
    op.drop_table("study_records")
    op.drop_table("evidence")
    op.drop_table("document_tables")
    op.drop_table("document_chunks")
    op.drop_table("documents")
    op.drop_table("projects")

