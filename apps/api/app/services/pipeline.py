import hashlib
import uuid

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models import JobStatus, JobType, PlanFile, ProcessingJob, Sheet
from app.services.pdf_index import pdf_page_count
from app.services.storage import LocalStorageService
from extraction.stub import index_sheets_for_plan_file, run_full_stub_pipeline


async def run_index_plan_file(plan_file_id: uuid.UUID) -> None:
    async with AsyncSessionLocal() as db:
        try:
            pf = await db.get(PlanFile, plan_file_id)
            if not pf:
                return
            storage = LocalStorageService()
            path = storage.open_path(pf.storage_key)
            count = pdf_page_count(path)
            pf.page_count = count
            digest = hashlib.sha256(storage.read_bytes(pf.storage_key)).hexdigest()
            pf.checksum = digest

            await db.execute(delete(Sheet).where(Sheet.plan_file_id == plan_file_id))
            await index_sheets_for_plan_file(db, plan_file_id=plan_file_id, pdf_path=path, page_count=count)
            await db.commit()
        except Exception:
            await db.rollback()
            raise


async def enqueue_stub_pipeline(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    plan_file_id: uuid.UUID | None,
) -> uuid.UUID:
    job = ProcessingJob(
        project_id=project_id,
        plan_file_id=plan_file_id,
        job_type=JobType.full_stub_pipeline,
        status=JobStatus.pending,
    )
    db.add(job)
    await db.flush()
    await db.refresh(job)
    return job.id


async def run_stub_pipeline_job(job_id: uuid.UUID) -> None:
    async with AsyncSessionLocal() as db:
        try:
            job = await db.get(ProcessingJob, job_id)
            if not job or not job.project_id:
                return
            await run_full_stub_pipeline(db, job_id, job.project_id, job.plan_file_id)
            await db.commit()
        except Exception:
            await db.rollback()
            raise
