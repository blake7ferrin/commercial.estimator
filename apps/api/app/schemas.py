from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models import (
    DataSource,
    EquipmentZone,
    ExceptionSeverity,
    JobStatus,
    JobType,
    LaborRateType,
    ProjectStatus,
    SheetStatus,
)


class ProjectCreate(BaseModel):
    name: str
    status: ProjectStatus | None = ProjectStatus.draft
    metadata: dict[str, Any] = Field(default_factory=dict)


class ProjectUpdate(BaseModel):
    name: str | None = None
    status: ProjectStatus | None = None
    metadata: dict[str, Any] | None = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    status: ProjectStatus
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class PlanFileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    storage_key: str
    original_filename: str
    mime_type: str
    page_count: int | None
    checksum: str | None
    created_at: datetime


class SheetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plan_file_id: uuid.UUID
    page_index: int
    sheet_type: str | None
    classification_confidence: float | None
    classification_source: DataSource | None
    manual_override: bool
    status: SheetStatus


class SheetPatch(BaseModel):
    sheet_type: str | None = None
    classification_confidence: float | None = None
    classification_source: DataSource | None = None
    manual_override: bool | None = None


class ApartmentLayoutCreate(BaseModel):
    code: str
    label: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ApartmentLayoutOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    label: str
    metadata_json: dict[str, Any]


class ProjectLayoutCountCreate(BaseModel):
    layout_id: uuid.UUID
    quantity: int
    source: DataSource = DataSource.manual
    confidence: float | None = None


class ProjectLayoutCountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    layout_id: uuid.UUID
    quantity: int
    source: DataSource
    confidence: float | None
    manual_override: bool


class ProjectLayoutCountPatch(BaseModel):
    quantity: int | None = None
    confidence: float | None = None
    source: DataSource | None = None
    manual_override: bool | None = None


class EquipmentLineCreate(BaseModel):
    zone: EquipmentZone
    item_key: str
    description: str = ""
    qty: Decimal = Decimal("0")
    unit: str = "ea"
    confidence: float | None = None
    source: DataSource = DataSource.manual
    unit_cost: Decimal | None = None
    notes: str | None = None


class EquipmentLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    zone: EquipmentZone
    item_key: str
    description: str
    qty: Decimal
    unit: str
    confidence: float | None
    source: DataSource
    manual_override: bool
    unit_cost: Decimal | None
    notes: str | None


class EquipmentLinePatch(BaseModel):
    zone: EquipmentZone | None = None
    item_key: str | None = None
    description: str | None = None
    qty: Decimal | None = None
    unit: str | None = None
    confidence: float | None = None
    source: DataSource | None = None
    unit_cost: Decimal | None = None
    notes: str | None = None
    manual_override: bool | None = None


class MaterialTemplateLineCreate(BaseModel):
    line_key: str
    description: str = ""
    unit: str = "ea"
    qty_per_unit: Decimal = Decimal("0")
    unit_cost: Decimal | None = None


class MaterialTemplateLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    layout_id: uuid.UUID
    line_key: str
    description: str
    unit: str
    qty_per_unit: Decimal
    unit_cost: Decimal | None


class MaterialTemplateLinePatch(BaseModel):
    line_key: str | None = None
    description: str | None = None
    unit: str | None = None
    qty_per_unit: Decimal | None = None
    unit_cost: Decimal | None = None


class HardDuctTemplateLineCreate(BaseModel):
    line_key: str
    description: str = ""
    unit: str = "lf"
    qty_per_unit: Decimal = Decimal("0")
    unit_cost: Decimal | None = None


class HardDuctTemplateLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    layout_id: uuid.UUID
    line_key: str
    description: str
    unit: str
    qty_per_unit: Decimal
    unit_cost: Decimal | None


class HardDuctTemplateLinePatch(BaseModel):
    line_key: str | None = None
    description: str | None = None
    unit: str | None = None
    qty_per_unit: Decimal | None = None
    unit_cost: Decimal | None = None


class LaborRuleCreate(BaseModel):
    rule_key: str
    rate_type: LaborRateType
    parameters: dict[str, Any] = Field(default_factory=dict)
    effective_from: date | None = None
    effective_to: date | None = None


class LaborRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    rule_key: str
    rate_type: LaborRateType
    parameters: dict[str, Any]
    effective_from: date | None
    effective_to: date | None


class VendorQuoteCreate(BaseModel):
    vendor: str
    line_key: str
    unit_cost: Decimal
    currency: str = "USD"
    valid_from: date | None = None
    valid_to: date | None = None


class VendorQuoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    vendor: str
    line_key: str
    unit_cost: Decimal
    currency: str
    valid_from: date | None
    valid_to: date | None


class EstimateWorkupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    version: int
    snapshot: dict[str, Any]
    total_cost: Decimal
    bid_price: Decimal
    frozen_at: datetime | None
    created_at: datetime


class ExceptionFlagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    entity_type: str | None
    entity_id: uuid.UUID | None
    severity: ExceptionSeverity
    code: str
    message: str
    resolved_at: datetime | None
    created_at: datetime


class ExceptionResolve(BaseModel):
    resolved: bool = True


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor: str
    action: str
    entity_type: str
    entity_id: uuid.UUID
    before_json: dict[str, Any] | None
    after_json: dict[str, Any] | None
    created_at: datetime


class ProcessingJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID | None
    plan_file_id: uuid.UUID | None
    job_type: JobType
    status: JobStatus
    error_message: str | None
    created_at: datetime
    updated_at: datetime
