"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-04-07

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    projectstatus = postgresql.ENUM("draft", "active", "archived", name="projectstatus")
    projectstatus.create(bind, checkfirst=True)

    datasource = postgresql.ENUM("ai", "manual", "imported", name="datasource")
    datasource.create(bind, checkfirst=True)

    labortratetype = postgresql.ENUM("per_sqft", "per_unit", "flat", name="labortratetype")
    labortratetype.create(bind, checkfirst=True)

    equipmentzone = postgresql.ENUM(
        "corridor", "common", "elevator", "mini_split", "dwelling", name="equipmentzone"
    )
    equipmentzone.create(bind, checkfirst=True)

    exceptionseverity = postgresql.ENUM("info", "warning", "error", name="exceptionseverity")
    exceptionseverity.create(bind, checkfirst=True)

    sheetstatus = postgresql.ENUM("pending", "indexed", "classified", "error", name="sheetstatus")
    sheetstatus.create(bind, checkfirst=True)

    jobtype = postgresql.ENUM(
        "index_sheets",
        "classify_sheets",
        "extract_layouts",
        "extract_equipment",
        "full_stub_pipeline",
        name="jobtype",
    )
    jobtype.create(bind, checkfirst=True)

    jobstatus = postgresql.ENUM("pending", "running", "completed", "failed", name="jobstatus")
    jobstatus.create(bind, checkfirst=True)

    op.create_table(
        "projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("status", projectstatus, nullable=False, server_default="draft"),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "apartment_layouts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_table(
        "labor_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rule_key", sa.String(length=128), nullable=False),
        sa.Column("rate_type", labortratetype, nullable=False),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("rule_key"),
    )
    op.create_table(
        "vendor_quotes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("vendor", sa.String(length=255), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("line_key", sa.String(length=128), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="USD"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "plan_files",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("original_filename", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=128), nullable=False, server_default="application/pdf"),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("checksum", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "project_layout_counts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("layout_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("source", datasource, nullable=False, server_default="manual"),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("manual_override", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("overridden_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("overridden_by", sa.String(length=255), nullable=True),
        sa.Column("provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["layout_id"], ["apartment_layouts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "layout_id", name="uq_project_layout"),
    )
    op.create_table(
        "equipment_count_lines",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("zone", equipmentzone, nullable=False),
        sa.Column("item_key", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("qty", sa.Numeric(precision=18, scale=4), nullable=False, server_default="0"),
        sa.Column("unit", sa.String(length=32), nullable=False, server_default="ea"),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("source", datasource, nullable=False, server_default="manual"),
        sa.Column("manual_override", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("unit_cost", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "estimate_workups",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("total_cost", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("bid_price", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("frozen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "version", name="uq_workup_version"),
    )
    op.create_table(
        "exception_flags",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=True),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("severity", exceptionseverity, nullable=False, server_default="warning"),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "audit_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor", sa.String(length=255), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("before", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("after", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "material_template_lines",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("layout_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("line_key", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("unit", sa.String(length=32), nullable=False, server_default="ea"),
        sa.Column("qty_per_unit", sa.Numeric(precision=18, scale=4), nullable=False, server_default="0"),
        sa.Column("unit_cost", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.ForeignKeyConstraint(["layout_id"], ["apartment_layouts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "hard_duct_template_lines",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("layout_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("line_key", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("unit", sa.String(length=32), nullable=False, server_default="lf"),
        sa.Column("qty_per_unit", sa.Numeric(precision=18, scale=4), nullable=False, server_default="0"),
        sa.Column("unit_cost", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.ForeignKeyConstraint(["layout_id"], ["apartment_layouts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "sheets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("plan_file_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("page_index", sa.Integer(), nullable=False),
        sa.Column("thumbnail_key", sa.String(length=512), nullable=True),
        sa.Column("sheet_type", sa.String(length=128), nullable=True),
        sa.Column("classification_confidence", sa.Float(), nullable=True),
        sa.Column("classification_source", datasource, nullable=True),
        sa.Column("manual_override", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("extraction_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("status", sheetstatus, nullable=False, server_default="pending"),
        sa.ForeignKeyConstraint(["plan_file_id"], ["plan_files.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_file_id", "page_index", name="uq_sheet_page"),
    )
    op.create_table(
        "processing_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("plan_file_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("job_type", jobtype, nullable=False),
        sa.Column("status", jobstatus, nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["plan_file_id"], ["plan_files.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("processing_jobs")
    op.drop_table("sheets")
    op.drop_table("hard_duct_template_lines")
    op.drop_table("material_template_lines")
    op.drop_table("audit_log")
    op.drop_table("exception_flags")
    op.drop_table("estimate_workups")
    op.drop_table("equipment_count_lines")
    op.drop_table("project_layout_counts")
    op.drop_table("plan_files")
    op.drop_table("vendor_quotes")
    op.drop_table("labor_rules")
    op.drop_table("apartment_layouts")
    op.drop_table("projects")

    bind = op.get_bind()
    postgresql.ENUM(name="jobstatus").drop(bind, checkfirst=True)
    postgresql.ENUM(name="jobtype").drop(bind, checkfirst=True)
    postgresql.ENUM(name="sheetstatus").drop(bind, checkfirst=True)
    postgresql.ENUM(name="exceptionseverity").drop(bind, checkfirst=True)
    postgresql.ENUM(name="equipmentzone").drop(bind, checkfirst=True)
    postgresql.ENUM(name="labortratetype").drop(bind, checkfirst=True)
    postgresql.ENUM(name="datasource").drop(bind, checkfirst=True)
    postgresql.ENUM(name="projectstatus").drop(bind, checkfirst=True)
