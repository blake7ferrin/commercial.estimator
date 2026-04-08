import uuid
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select

from app.deps import ApiKeyDep, DbSession
from app.models import DataSource, EquipmentCountLine, Project as ProjectModel
from app.schemas import EquipmentLineCreate, EquipmentLineOut, EquipmentLinePatch
from app.services.audit import write_audit

router = APIRouter(tags=["equipment"])


@router.get("/projects/{project_id}/equipment", response_model=list[EquipmentLineOut])
async def list_equipment(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[EquipmentCountLine]:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    res = await db.execute(
        select(EquipmentCountLine).where(EquipmentCountLine.project_id == project_id)
    )
    return list(res.scalars().all())


@router.post(
    "/projects/{project_id}/equipment",
    response_model=EquipmentLineOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_equipment_line(
    project_id: uuid.UUID,
    body: EquipmentLineCreate,
    db: DbSession,
    _: ApiKeyDep,
) -> EquipmentCountLine:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    row = EquipmentCountLine(
        project_id=project_id,
        zone=body.zone,
        item_key=body.item_key,
        description=body.description,
        qty=body.qty,
        unit=body.unit,
        confidence=body.confidence,
        source=body.source,
        unit_cost=body.unit_cost,
        notes=body.notes,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


@router.patch("/equipment-lines/{line_id}", response_model=EquipmentLineOut)
async def patch_equipment_line(
    line_id: uuid.UUID,
    body: EquipmentLinePatch,
    db: DbSession,
    _: ApiKeyDep,
    x_actor: Annotated[str | None, Header()] = None,
) -> EquipmentCountLine:
    row = await db.get(EquipmentCountLine, line_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    actor = x_actor or "internal"
    before = {
        "zone": row.zone.value,
        "item_key": row.item_key,
        "qty": float(row.qty),
        "unit_cost": float(row.unit_cost) if row.unit_cost is not None else None,
        "source": row.source.value,
    }
    incoming = body.model_dump(exclude_unset=True)
    if body.zone is not None:
        row.zone = body.zone
    if body.item_key is not None:
        row.item_key = body.item_key
    if body.description is not None:
        row.description = body.description
    if body.qty is not None:
        row.qty = body.qty
    if body.unit is not None:
        row.unit = body.unit
    if body.confidence is not None:
        row.confidence = body.confidence
    if body.source is not None:
        row.source = body.source
    if body.unit_cost is not None:
        row.unit_cost = body.unit_cost
    if body.notes is not None:
        row.notes = body.notes
    if body.manual_override is not None:
        row.manual_override = body.manual_override
    edit_keys = {"qty", "unit_cost", "item_key", "zone", "description", "unit", "notes", "confidence"}
    if incoming.keys() & edit_keys:
        if "manual_override" not in incoming:
            row.manual_override = True
        row.source = DataSource.manual
    after = {
        "zone": row.zone.value,
        "item_key": row.item_key,
        "qty": float(row.qty),
        "unit_cost": float(row.unit_cost) if row.unit_cost is not None else None,
        "source": row.source.value,
    }
    await write_audit(
        db,
        actor=actor,
        action="update",
        entity_type="equipment_count_line",
        entity_id=row.id,
        before=before,
        after=after,
    )
    await db.commit()
    await db.refresh(row)
    return row


@router.delete("/equipment-lines/{line_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_equipment_line(line_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> None:
    row = await db.get(EquipmentCountLine, line_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    await db.delete(row)
    await db.commit()
