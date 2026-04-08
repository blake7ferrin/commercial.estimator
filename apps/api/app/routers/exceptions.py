import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.deps import ApiKeyDep, DbSession
from app.models import ExceptionFlag, Project as ProjectModel
from app.schemas import ExceptionFlagOut, ExceptionResolve

router = APIRouter(tags=["exceptions"])


@router.get("/projects/{project_id}/exceptions", response_model=list[ExceptionFlagOut])
async def list_exceptions(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[ExceptionFlag]:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    res = await db.execute(
        select(ExceptionFlag)
        .where(ExceptionFlag.project_id == project_id)
        .order_by(ExceptionFlag.created_at.desc(), ExceptionFlag.code)
    )
    return list(res.scalars().all())


@router.patch("/exceptions/{flag_id}", response_model=ExceptionFlagOut)
async def resolve_exception(
    flag_id: uuid.UUID,
    body: ExceptionResolve,
    db: DbSession,
    _: ApiKeyDep,
) -> ExceptionFlag:
    row = await db.get(ExceptionFlag, flag_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    if body.resolved:
        row.resolved_at = datetime.now(timezone.utc)
    else:
        row.resolved_at = None
    await db.commit()
    await db.refresh(row)
    return row
