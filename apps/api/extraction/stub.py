"""Stub extraction implementations with deterministic low-confidence outputs."""

import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    ApartmentLayout,
    DataSource,
    EquipmentCountLine,
    EquipmentZone,
    ExceptionFlag,
    ExceptionSeverity,
    JobStatus,
    PlanFile,
    ProcessingJob,
    ProjectLayoutCount,
    Sheet,
    SheetStatus,
)
from extraction.protocols import EquipmentExtractor, LayoutDetector, SheetClassifier


class StubSheetClassifier:
    async def classify_sheet(
        self,
        db: AsyncSession,
        *,
        sheet_id: str,
        page_index: int,
    ) -> tuple[str | None, float, dict]:
        types = ["floor_plan", "reflected_ceiling", "mechanical", "details", "cover"]
        sheet_type = types[page_index % len(types)]
        confidence = 0.45
        payload = {"stub": True, "page_index": page_index, "model": "stub-v1"}
        return sheet_type, confidence, payload


class StubLayoutDetector:
    async def detect_layout_counts(
        self,
        db: AsyncSession,
        *,
        project_id: str,
    ) -> list[dict[str, Any]]:
        pid = uuid.UUID(project_id)
        result = await db.execute(select(ApartmentLayout))
        layouts = list(result.scalars().all())
        if not layouts:
            a1 = ApartmentLayout(code="A1", label="1BR Typical", metadata_json={})
            b2 = ApartmentLayout(code="B2", label="2BR Typical", metadata_json={})
            db.add_all([a1, b2])
            await db.flush()
            layouts = [a1, b2]
        return [
            {
                "layout_id": str(layouts[0].id),
                "layout_code": layouts[0].code,
                "quantity": 24,
                "confidence": 0.42,
                "provenance": {"stub": True},
            },
            {
                "layout_id": str(layouts[1].id),
                "layout_code": layouts[1].code,
                "quantity": 12,
                "confidence": 0.38,
                "provenance": {"stub": True},
            },
        ]


class StubEquipmentExtractor:
    async def extract_equipment(
        self,
        db: AsyncSession,
        *,
        project_id: str,
    ) -> list[dict[str, Any]]:
        return [
            {
                "zone": EquipmentZone.corridor,
                "item_key": "vav-box",
                "description": "Corridor VAV (stub)",
                "qty": 8,
                "unit": "ea",
                "confidence": 0.5,
                "notes": "stub extraction",
            },
            {
                "zone": EquipmentZone.common,
                "item_key": "rtu-01",
                "description": "Common area RTU (stub)",
                "qty": 2,
                "unit": "ea",
                "confidence": 0.48,
            },
            {
                "zone": EquipmentZone.elevator,
                "item_key": "elev-fan",
                "description": "Elevator machine room fan (stub)",
                "qty": 4,
                "unit": "ea",
                "confidence": 0.4,
            },
            {
                "zone": EquipmentZone.mini_split,
                "item_key": "ms-18k",
                "description": "18k mini split heads (stub)",
                "qty": 6,
                "unit": "ea",
                "confidence": 0.35,
            },
            {
                "zone": EquipmentZone.dwelling,
                "item_key": "ptac",
                "description": "PTAC units (stub)",
                "qty": 36,
                "unit": "ea",
                "confidence": 0.33,
            },
        ]


async def index_sheets_for_plan_file(
    db: AsyncSession,
    *,
    plan_file_id: uuid.UUID,
    pdf_path: str,
    page_count: int,
) -> None:
    for i in range(page_count):
        sheet = Sheet(
            plan_file_id=plan_file_id,
            page_index=i,
            status=SheetStatus.indexed,
        )
        db.add(sheet)
    await db.flush()


async def run_classify_sheets(
    db: AsyncSession,
    plan_file_id: uuid.UUID,
    classifier: SheetClassifier | None = None,
) -> None:
    clf = classifier or StubSheetClassifier()
    result = await db.execute(select(Sheet).where(Sheet.plan_file_id == plan_file_id))
    sheets = list(result.scalars().all())
    for s in sheets:
        st, conf, payload = await clf.classify_sheet(db, sheet_id=str(s.id), page_index=s.page_index)
        s.sheet_type = st
        s.classification_confidence = conf
        s.classification_source = DataSource.ai
        s.extraction_payload = payload
        s.status = SheetStatus.classified
    await db.flush()


async def apply_layout_counts(
    db: AsyncSession,
    project_id: uuid.UUID,
    detector: LayoutDetector | None = None,
) -> None:
    det = detector or StubLayoutDetector()
    items = await det.detect_layout_counts(db, project_id=str(project_id))
    for item in items:
        lid = uuid.UUID(item["layout_id"])
        existing = await db.execute(
            select(ProjectLayoutCount).where(
                ProjectLayoutCount.project_id == project_id,
                ProjectLayoutCount.layout_id == lid,
            )
        )
        row = existing.scalar_one_or_none()
        if row:
            row.quantity = int(item["quantity"])
            row.confidence = float(item["confidence"])
            row.source = DataSource.ai
            row.provenance = item.get("provenance")
        else:
            db.add(
                ProjectLayoutCount(
                    project_id=project_id,
                    layout_id=lid,
                    quantity=int(item["quantity"]),
                    confidence=float(item["confidence"]),
                    source=DataSource.ai,
                    provenance=item.get("provenance"),
                )
            )
    await db.flush()


async def apply_equipment_lines(
    db: AsyncSession,
    project_id: uuid.UUID,
    extractor: EquipmentExtractor | None = None,
) -> None:
    await db.execute(
        delete(EquipmentCountLine).where(
            EquipmentCountLine.project_id == project_id,
            EquipmentCountLine.source == DataSource.ai,
        )
    )
    ext = extractor or StubEquipmentExtractor()
    lines = await ext.extract_equipment(db, project_id=str(project_id))
    for line in lines:
        db.add(
            EquipmentCountLine(
                project_id=project_id,
                zone=line["zone"],
                item_key=line["item_key"],
                description=line.get("description") or "",
                qty=line["qty"],
                unit=line.get("unit") or "ea",
                confidence=line.get("confidence"),
                source=DataSource.ai,
                notes=line.get("notes"),
                provenance={"stub": True},
            )
        )
    await db.flush()


async def add_stub_exceptions(db: AsyncSession, project_id: uuid.UUID) -> None:
    await db.execute(
        delete(ExceptionFlag).where(
            ExceptionFlag.project_id == project_id,
            ExceptionFlag.code.in_(["LOW_CONFIDENCE_STUB", "CLASSIFICATION_REVIEW"]),
        )
    )
    db.add_all(
        [
            ExceptionFlag(
                project_id=project_id,
                entity_type="extraction",
                entity_id=None,
                severity=ExceptionSeverity.warning,
                code="LOW_CONFIDENCE_STUB",
                message="Stub pipeline used; all AI confidences are placeholders. Review all counts.",
            ),
            ExceptionFlag(
                project_id=project_id,
                entity_type="sheet",
                entity_id=None,
                severity=ExceptionSeverity.info,
                code="CLASSIFICATION_REVIEW",
                message="Sheet classifications are stubbed; verify mechanical vs architectural pages.",
            ),
        ]
    )
    await db.flush()


async def run_full_stub_pipeline(
    db: AsyncSession,
    job_id: uuid.UUID,
    project_id: uuid.UUID,
    plan_file_id: uuid.UUID | None,
) -> None:
    job = await db.get(ProcessingJob, job_id)
    if job:
        job.status = JobStatus.running
        await db.flush()

    try:
        if plan_file_id:
            pf = await db.get(PlanFile, plan_file_id)
            if pf:
                await run_classify_sheets(db, plan_file_id)
        await apply_layout_counts(db, project_id)
        await apply_equipment_lines(db, project_id)
        await add_stub_exceptions(db, project_id)
        if job:
            job.status = JobStatus.completed
            job.error_message = None
    except Exception as e:
        if job:
            job.status = JobStatus.failed
            job.error_message = str(e)
        raise
