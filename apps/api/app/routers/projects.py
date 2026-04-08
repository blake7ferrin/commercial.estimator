import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select

from app.deps import ApiKeyDep, DbSession
from app.models import PlanFile, ProjectStatus, Project as ProjectModel
from app.schemas import PlanFileOut, ProjectCreate, ProjectOut, ProjectUpdate
from app.services.pipeline import enqueue_stub_pipeline, run_stub_pipeline_job
from app.services.seed_demo import seed_demo_for_project

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectOut])
async def list_projects(db: DbSession, _: ApiKeyDep) -> list[ProjectModel]:
    res = await db.execute(select(ProjectModel).order_by(ProjectModel.created_at.desc()))
    return list(res.scalars().all())


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(body: ProjectCreate, db: DbSession, _: ApiKeyDep) -> ProjectModel:
    p = ProjectModel(
        name=body.name,
        status=body.status or ProjectStatus.draft,
        metadata_json=body.metadata,
    )
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return p


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> ProjectModel:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: uuid.UUID,
    body: ProjectUpdate,
    db: DbSession,
    _: ApiKeyDep,
) -> ProjectModel:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    if body.name is not None:
        p.name = body.name
    if body.status is not None:
        p.status = body.status
    if body.metadata is not None:
        p.metadata_json = body.metadata
    await db.commit()
    await db.refresh(p)
    return p


@router.get("/{project_id}/plan-files", response_model=list[PlanFileOut])
async def list_plan_files(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[PlanFile]:
    res = await db.execute(
        select(PlanFile).where(PlanFile.project_id == project_id).order_by(PlanFile.created_at.desc())
    )
    return list(res.scalars().all())


class ProcessRequest(BaseModel):
    plan_file_id: uuid.UUID | None = None


@router.post("/{project_id}/process", status_code=status.HTTP_202_ACCEPTED)
async def start_process(
    project_id: uuid.UUID,
    db: DbSession,
    _: ApiKeyDep,
    background: BackgroundTasks,
    body: ProcessRequest | None = None,
) -> dict:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    plan_file_id = body.plan_file_id if body else None
    if plan_file_id is None:
        res = await db.execute(
            select(PlanFile).where(PlanFile.project_id == project_id).order_by(PlanFile.created_at.desc()).limit(1)
        )
        latest = res.scalar_one_or_none()
        plan_file_id = latest.id if latest else None
    job_id = await enqueue_stub_pipeline(db, project_id=project_id, plan_file_id=plan_file_id)
    await db.commit()
    background.add_task(run_stub_pipeline_job, job_id)
    return {"job_id": str(job_id), "status": "accepted"}


@router.post("/{project_id}/seed-demo-costs")
async def seed_demo_costs(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> dict:
    """Create sample layouts, template lines, quotes, labor, and equipment unit costs for this project."""
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    summary = await seed_demo_for_project(db, project_id)
    await db.commit()
    return {"ok": True, **summary}
