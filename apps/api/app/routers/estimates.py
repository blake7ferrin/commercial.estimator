import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import delete, select

from app.deps import ApiKeyDep, DbSession
from app.models import EstimateWorkup, ExceptionFlag, Project as ProjectModel
from app.schemas import EstimateWorkupOut
from app.services.excel_export import build_workup_workbook
from estimating.engine import build_estimate, next_workup_version

router = APIRouter(tags=["estimates"])

AUTO_EXCEPTION_CODES = (
    "MISSING_UNIT_COST_TEMPLATE",
    "MISSING_UNIT_COST_EQUIPMENT",
    "LOW_CONFIDENCE_LAYOUT_QTY",
    "LOW_CONFIDENCE_EQUIPMENT",
)


@router.post(
    "/projects/{project_id}/workups:generate",
    response_model=EstimateWorkupOut,
    status_code=status.HTTP_201_CREATED,
)
async def generate_workup(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> EstimateWorkup:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")

    await db.execute(
        delete(ExceptionFlag).where(
            ExceptionFlag.project_id == project_id,
            ExceptionFlag.resolved_at.is_(None),
            ExceptionFlag.code.in_(AUTO_EXCEPTION_CODES),
        )
    )

    snapshot, total_cost, bid_price, new_exceptions = await build_estimate(db, project_id=project_id)
    for ex in new_exceptions:
        db.add(ex)

    version = await next_workup_version(db, project_id)
    workup = EstimateWorkup(
        project_id=project_id,
        version=version,
        snapshot=snapshot,
        total_cost=total_cost,
        bid_price=bid_price,
    )
    db.add(workup)
    await db.commit()
    await db.refresh(workup)
    return workup


@router.get("/projects/{project_id}/workups", response_model=list[EstimateWorkupOut])
async def list_workups(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[EstimateWorkup]:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    res = await db.execute(
        select(EstimateWorkup)
        .where(EstimateWorkup.project_id == project_id)
        .order_by(EstimateWorkup.version.desc())
    )
    return list(res.scalars().all())


@router.get("/projects/{project_id}/workups/{version}", response_model=EstimateWorkupOut)
async def get_workup(project_id: uuid.UUID, version: int, db: DbSession, _: ApiKeyDep) -> EstimateWorkup:
    res = await db.execute(
        select(EstimateWorkup).where(
            EstimateWorkup.project_id == project_id,
            EstimateWorkup.version == version,
        )
    )
    w = res.scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="Work-up not found")
    return w


@router.get("/projects/{project_id}/workups/{version}/export.xlsx")
async def export_workup_xlsx(
    project_id: uuid.UUID,
    version: int,
    db: DbSession,
    _: ApiKeyDep,
) -> Response:
    res = await db.execute(
        select(EstimateWorkup).where(
            EstimateWorkup.project_id == project_id,
            EstimateWorkup.version == version,
        )
    )
    w = res.scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="Work-up not found")
    snap = dict(w.snapshot)
    ex_res = await db.execute(
        select(ExceptionFlag).where(ExceptionFlag.project_id == project_id)
    )
    ex_list = list(ex_res.scalars().all())
    snap["exceptions_export"] = [
        {
            "severity": e.severity.value,
            "code": e.code,
            "message": e.message,
            "resolved": bool(e.resolved_at),
        }
        for e in ex_list
    ]
    data = build_workup_workbook(snap, w.version)
    filename = f"estimate-project-{project_id}-v{version}.xlsx"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
