import uuid
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from sqlalchemy import select

from app.deps import ApiKeyDep, DbSession
from app.models import DataSource, PlanFile, Sheet
from app.schemas import SheetOut, SheetPatch
from app.services.audit import write_audit

router = APIRouter(tags=["sheets"])


@router.get("/projects/{project_id}/sheets", response_model=list[SheetOut])
async def list_project_sheets(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[Sheet]:
    res = await db.execute(
        select(Sheet)
        .join(PlanFile, Sheet.plan_file_id == PlanFile.id)
        .where(PlanFile.project_id == project_id)
        .order_by(PlanFile.created_at.desc(), Sheet.page_index)
    )
    return list(res.scalars().all())


@router.patch("/sheets/{sheet_id}", response_model=SheetOut)
async def patch_sheet(
    sheet_id: uuid.UUID,
    body: SheetPatch,
    db: DbSession,
    _: ApiKeyDep,
    x_actor: Annotated[str | None, Header()] = None,
) -> Sheet:
    s = await db.get(Sheet, sheet_id)
    if not s:
        raise HTTPException(status_code=404, detail="Sheet not found")
    actor = x_actor or "internal"
    before = {
        "sheet_type": s.sheet_type,
        "classification_confidence": s.classification_confidence,
        "classification_source": s.classification_source.value if s.classification_source else None,
        "manual_override": s.manual_override,
    }
    incoming = body.model_dump(exclude_unset=True)
    if body.sheet_type is not None:
        s.sheet_type = body.sheet_type
    if body.classification_confidence is not None:
        s.classification_confidence = body.classification_confidence
    if body.classification_source is not None:
        s.classification_source = body.classification_source
    if body.manual_override is not None:
        s.manual_override = body.manual_override
    value_keys = {"sheet_type", "classification_confidence"}
    if incoming.keys() & value_keys:
        if "manual_override" not in incoming:
            s.manual_override = True
        s.classification_source = DataSource.manual
    after = {
        "sheet_type": s.sheet_type,
        "classification_confidence": s.classification_confidence,
        "classification_source": s.classification_source.value if s.classification_source else None,
        "manual_override": s.manual_override,
    }
    await write_audit(
        db,
        actor=actor,
        action="update",
        entity_type="sheet",
        entity_id=s.id,
        before=before,
        after=after,
    )
    await db.commit()
    await db.refresh(s)
    return s
