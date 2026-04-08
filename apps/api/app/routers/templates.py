import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.deps import ApiKeyDep, DbSession
from app.models import ApartmentLayout, HardDuctTemplateLine, MaterialTemplateLine
from app.schemas import (
    HardDuctTemplateLineCreate,
    HardDuctTemplateLineOut,
    HardDuctTemplateLinePatch,
    MaterialTemplateLineCreate,
    MaterialTemplateLineOut,
    MaterialTemplateLinePatch,
)

router = APIRouter(tags=["templates"])


async def _get_layout(layout_id: uuid.UUID, db) -> ApartmentLayout:
    layout = await db.get(ApartmentLayout, layout_id)
    if not layout:
        raise HTTPException(status_code=404, detail="Layout not found")
    return layout


@router.get("/layouts/{layout_id}/material-lines", response_model=list[MaterialTemplateLineOut])
async def list_material_lines(layout_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[MaterialTemplateLine]:
    await _get_layout(layout_id, db)
    res = await db.execute(
        select(MaterialTemplateLine).where(MaterialTemplateLine.layout_id == layout_id)
    )
    return list(res.scalars().all())


@router.post(
    "/layouts/{layout_id}/material-lines",
    response_model=MaterialTemplateLineOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_material_line(
    layout_id: uuid.UUID,
    body: MaterialTemplateLineCreate,
    db: DbSession,
    _: ApiKeyDep,
) -> MaterialTemplateLine:
    await _get_layout(layout_id, db)
    row = MaterialTemplateLine(
        layout_id=layout_id,
        line_key=body.line_key,
        description=body.description,
        unit=body.unit,
        qty_per_unit=body.qty_per_unit,
        unit_cost=body.unit_cost,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


@router.patch("/material-template-lines/{line_id}", response_model=MaterialTemplateLineOut)
async def patch_material_line(
    line_id: uuid.UUID,
    body: MaterialTemplateLinePatch,
    db: DbSession,
    _: ApiKeyDep,
) -> MaterialTemplateLine:
    row = await db.get(MaterialTemplateLine, line_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    if body.line_key is not None:
        row.line_key = body.line_key
    if body.description is not None:
        row.description = body.description
    if body.unit is not None:
        row.unit = body.unit
    if body.qty_per_unit is not None:
        row.qty_per_unit = body.qty_per_unit
    if body.unit_cost is not None:
        row.unit_cost = body.unit_cost
    await db.commit()
    await db.refresh(row)
    return row


@router.delete("/material-template-lines/{line_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_material_line(line_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> None:
    row = await db.get(MaterialTemplateLine, line_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    await db.delete(row)
    await db.commit()


@router.get("/layouts/{layout_id}/hard-duct-lines", response_model=list[HardDuctTemplateLineOut])
async def list_hard_duct_lines(layout_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[HardDuctTemplateLine]:
    await _get_layout(layout_id, db)
    res = await db.execute(
        select(HardDuctTemplateLine).where(HardDuctTemplateLine.layout_id == layout_id)
    )
    return list(res.scalars().all())


@router.post(
    "/layouts/{layout_id}/hard-duct-lines",
    response_model=HardDuctTemplateLineOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_hard_duct_line(
    layout_id: uuid.UUID,
    body: HardDuctTemplateLineCreate,
    db: DbSession,
    _: ApiKeyDep,
) -> HardDuctTemplateLine:
    await _get_layout(layout_id, db)
    row = HardDuctTemplateLine(
        layout_id=layout_id,
        line_key=body.line_key,
        description=body.description,
        unit=body.unit,
        qty_per_unit=body.qty_per_unit,
        unit_cost=body.unit_cost,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


@router.patch("/hard-duct-template-lines/{line_id}", response_model=HardDuctTemplateLineOut)
async def patch_hard_duct_line(
    line_id: uuid.UUID,
    body: HardDuctTemplateLinePatch,
    db: DbSession,
    _: ApiKeyDep,
) -> HardDuctTemplateLine:
    row = await db.get(HardDuctTemplateLine, line_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    if body.line_key is not None:
        row.line_key = body.line_key
    if body.description is not None:
        row.description = body.description
    if body.unit is not None:
        row.unit = body.unit
    if body.qty_per_unit is not None:
        row.qty_per_unit = body.qty_per_unit
    if body.unit_cost is not None:
        row.unit_cost = body.unit_cost
    await db.commit()
    await db.refresh(row)
    return row


@router.delete("/hard-duct-template-lines/{line_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_hard_duct_line(line_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> None:
    row = await db.get(HardDuctTemplateLine, line_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    await db.delete(row)
    await db.commit()
