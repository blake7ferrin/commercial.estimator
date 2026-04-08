import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.deps import ApiKeyDep, DbSession
from app.models import ProcessingJob, Project as ProjectModel
from app.schemas import ProcessingJobOut

router = APIRouter(tags=["jobs"])


@router.get("/projects/{project_id}/jobs", response_model=list[ProcessingJobOut])
async def list_jobs(project_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> list[ProcessingJob]:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    res = await db.execute(
        select(ProcessingJob)
        .where(ProcessingJob.project_id == project_id)
        .order_by(ProcessingJob.created_at.desc())
    )
    return list(res.scalars().all())


@router.get("/jobs/{job_id}", response_model=ProcessingJobOut)
async def get_job(job_id: uuid.UUID, db: DbSession, _: ApiKeyDep) -> ProcessingJob:
    job = await db.get(ProcessingJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
