from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.deps import ApiKeyDep, DbSession
from app.models import AuditLog
from app.schemas import AuditLogOut

router = APIRouter(prefix="/audit-log", tags=["audit"])


@router.get("", response_model=list[AuditLogOut])
async def list_audit(
    db: DbSession,
    _: ApiKeyDep,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AuditLog]:
    res = await db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
    )
    return list(res.scalars().all())
