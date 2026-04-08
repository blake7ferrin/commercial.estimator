import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.deps import ApiKeyDep, DbSession
from app.models import ApartmentLayout, DataSource, ProjectLayoutCount, Project as ProjectModel
from app.schemas import (
    ApartmentLayoutCreate,
    ApartmentLayoutOut,
    ProjectLayoutCountCreate,
    ProjectLayoutCountOut,
    ProjectLayoutCountPatch,
)
from app.services.audit import write_audit

router = APIRouter(tags=["layouts"])


@router.get("/layouts", response_model=list[ApartmentLayoutOut])
async def list_layout_catalog(db: DbSession, _: ApiKeyDep) -> list[ApartmentLayout]:
    res = await db.execute(select(ApartmentLayout).order_by(ApartmentLayout.code))
    return list(res.scalars().all())


@router.post("/layouts", response_model=ApartmentLayoutOut, status_code=status.HTTP_201_CREATED)
async def create_layout(body: ApartmentLayoutCreate, db: DbSession, _: ApiKeyDep) -> ApartmentLayout:
    row = ApartmentLayout(code=body.code, label=body.label, metadata_json=body.metadata)
    db.add(row)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Layout code may already exist") from None
    await db.refresh(row)
    return row


@router.get("/projects/{project_id}/layout-counts", response_model=list[ProjectLayoutCountOut])
async def list_layout_counts(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[ProjectLayoutCount]:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    res = await db.execute(
        select(ProjectLayoutCount).where(ProjectLayoutCount.project_id == project_id)
    )
    return list(res.scalars().all())


@router.post(
    "/projects/{project_id}/layout-counts",
    response_model=ProjectLayoutCountOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_layout_count(
    project_id: uuid.UUID,
    body: ProjectLayoutCountCreate,
    db: DbSession,
    _: ApiKeyDep,
) -> ProjectLayoutCount:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    row = ProjectLayoutCount(
        project_id=project_id,
        layout_id=body.layout_id,
        quantity=body.quantity,
        source=body.source,
        confidence=body.confidence,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


@router.patch("/project-layout-counts/{row_id}", response_model=ProjectLayoutCountOut)
async def patch_layout_count(
    row_id: uuid.UUID,
    body: ProjectLayoutCountPatch,
    db: DbSession,
    _: ApiKeyDep,
    x_actor: Annotated[str | None, Header()] = None,
) -> ProjectLayoutCount:
    row = await db.get(ProjectLayoutCount, row_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    actor = x_actor or "internal"
    before = {"quantity": row.quantity, "confidence": row.confidence, "source": row.source.value}
    incoming = body.model_dump(exclude_unset=True)
    if body.quantity is not None:
        row.quantity = body.quantity
    if body.confidence is not None:
        row.confidence = body.confidence
    if body.source is not None:
        row.source = body.source
    if body.manual_override is not None:
        row.manual_override = body.manual_override
    value_keys = {"quantity", "confidence"}
    if incoming.keys() & value_keys:
        if "manual_override" not in incoming:
            row.manual_override = True
        row.source = DataSource.manual
        row.overridden_at = datetime.now(timezone.utc)
        row.overridden_by = actor
    after = {"quantity": row.quantity, "confidence": row.confidence, "source": row.source.value}
    await write_audit(
        db,
        actor=actor,
        action="update",
        entity_type="project_layout_count",
        entity_id=row.id,
        before=before,
        after=after,
    )
    await db.commit()
    await db.refresh(row)
    return row
