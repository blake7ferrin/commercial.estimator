import enum
import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ProjectStatus(str, enum.Enum):
    draft = "draft"
    active = "active"
    archived = "archived"


class SheetStatus(str, enum.Enum):
    pending = "pending"
    indexed = "indexed"
    classified = "classified"
    error = "error"


class DataSource(str, enum.Enum):
    ai = "ai"
    manual = "manual"
    imported = "imported"


class EquipmentZone(str, enum.Enum):
    corridor = "corridor"
    common = "common"
    elevator = "elevator"
    mini_split = "mini_split"
    dwelling = "dwelling"


class LaborRateType(str, enum.Enum):
    per_sqft = "per_sqft"
    per_unit = "per_unit"
    flat = "flat"


class JobType(str, enum.Enum):
    index_sheets = "index_sheets"
    classify_sheets = "classify_sheets"
    extract_layouts = "extract_layouts"
    extract_equipment = "extract_equipment"
    full_stub_pipeline = "full_stub_pipeline"


class JobStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class ExceptionSeverity(str, enum.Enum):
    info = "info"
    warning = "warning"
    error = "error"


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[ProjectStatus] = mapped_column(Enum(ProjectStatus), default=ProjectStatus.draft)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    plan_files = relationship("PlanFile", back_populates="project", cascade="all, delete-orphan")
    layout_counts = relationship("ProjectLayoutCount", back_populates="project", cascade="all, delete-orphan")
    equipment_lines = relationship("EquipmentCountLine", back_populates="project", cascade="all, delete-orphan")
    workups = relationship("EstimateWorkup", back_populates="project", cascade="all, delete-orphan")
    exceptions = relationship("ExceptionFlag", back_populates="project", cascade="all, delete-orphan")
    jobs = relationship("ProcessingJob", back_populates="project", cascade="all, delete-orphan")


class PlanFile(Base):
    __tablename__ = "plan_files"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), default="application/pdf")
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="plan_files")
    sheets = relationship("Sheet", back_populates="plan_file", cascade="all, delete-orphan")


class Sheet(Base):
    __tablename__ = "sheets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("plan_files.id", ondelete="CASCADE"), nullable=False
    )
    page_index: Mapped[int] = mapped_column(Integer, nullable=False)
    thumbnail_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    sheet_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    classification_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    classification_source: Mapped[DataSource | None] = mapped_column(Enum(DataSource), nullable=True)
    manual_override: Mapped[bool] = mapped_column(Boolean, default=False)
    extraction_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    provenance: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[SheetStatus] = mapped_column(Enum(SheetStatus), default=SheetStatus.pending)

    plan_file = relationship("PlanFile", back_populates="sheets")

    __table_args__ = (UniqueConstraint("plan_file_id", "page_index", name="uq_sheet_page"),)


class ApartmentLayout(Base):
    __tablename__ = "apartment_layouts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, default=dict)

    layout_counts = relationship("ProjectLayoutCount", back_populates="layout")
    material_lines = relationship("MaterialTemplateLine", back_populates="layout", cascade="all, delete-orphan")
    hard_duct_lines = relationship("HardDuctTemplateLine", back_populates="layout", cascade="all, delete-orphan")


class ProjectLayoutCount(Base):
    __tablename__ = "project_layout_counts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    layout_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("apartment_layouts.id", ondelete="CASCADE"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[DataSource] = mapped_column(Enum(DataSource), default=DataSource.manual)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    manual_override: Mapped[bool] = mapped_column(Boolean, default=False)
    overridden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    overridden_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    provenance: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    project = relationship("Project", back_populates="layout_counts")
    layout = relationship("ApartmentLayout", back_populates="layout_counts")

    __table_args__ = (UniqueConstraint("project_id", "layout_id", name="uq_project_layout"),)


class EquipmentCountLine(Base):
    __tablename__ = "equipment_count_lines"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    zone: Mapped[EquipmentZone] = mapped_column(Enum(EquipmentZone), nullable=False)
    item_key: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    qty: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False, default=0)
    unit: Mapped[str] = mapped_column(String(32), default="ea")
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[DataSource] = mapped_column(Enum(DataSource), default=DataSource.manual)
    manual_override: Mapped[bool] = mapped_column(Boolean, default=False)
    unit_cost: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    provenance: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    project = relationship("Project", back_populates="equipment_lines")


class MaterialTemplateLine(Base):
    __tablename__ = "material_template_lines"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    layout_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("apartment_layouts.id", ondelete="CASCADE"), nullable=False
    )
    line_key: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    unit: Mapped[str] = mapped_column(String(32), default="ea")
    qty_per_unit: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False, default=0)
    unit_cost: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)

    layout = relationship("ApartmentLayout", back_populates="material_lines")


class HardDuctTemplateLine(Base):
    __tablename__ = "hard_duct_template_lines"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    layout_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("apartment_layouts.id", ondelete="CASCADE"), nullable=False
    )
    line_key: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    unit: Mapped[str] = mapped_column(String(32), default="lf")
    qty_per_unit: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False, default=0)
    unit_cost: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)

    layout = relationship("ApartmentLayout", back_populates="hard_duct_lines")


class LaborRule(Base):
    __tablename__ = "labor_rules"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    rate_type: Mapped[LaborRateType] = mapped_column(Enum(LaborRateType), nullable=False)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)


class VendorQuote(Base):
    __tablename__ = "vendor_quotes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor: Mapped[str] = mapped_column(String(255), nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    line_key: Mapped[str] = mapped_column(String(128), nullable=False)
    unit_cost: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD")


class EstimateWorkup(Base):
    __tablename__ = "estimate_workups"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    total_cost: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False)
    bid_price: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False)
    frozen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="workups")

    __table_args__ = (UniqueConstraint("project_id", "version", name="uq_workup_version"),)


class ExceptionFlag(Base):
    __tablename__ = "exception_flags"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    entity_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    severity: Mapped[ExceptionSeverity] = mapped_column(Enum(ExceptionSeverity), default=ExceptionSeverity.warning)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="exceptions")


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    before_json: Mapped[dict[str, Any] | None] = mapped_column("before", JSONB, nullable=True)
    after_json: Mapped[dict[str, Any] | None] = mapped_column("after", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=True
    )
    plan_file_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("plan_files.id", ondelete="SET NULL"), nullable=True
    )
    job_type: Mapped[JobType] = mapped_column(Enum(JobType), nullable=False)
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.pending)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    project = relationship("Project", back_populates="jobs")
