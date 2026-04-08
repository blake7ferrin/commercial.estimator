import uuid

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile, status

from app.deps import ApiKeyDep, DbSession
from app.models import PlanFile, Project as ProjectModel
from app.schemas import PlanFileOut
from app.services.pipeline import run_index_plan_file
from app.services.storage import LocalStorageService

router = APIRouter(tags=["uploads"])


@router.post("/projects/{project_id}/files", response_model=PlanFileOut, status_code=status.HTTP_201_CREATED)
async def upload_plan_pdf(
    project_id: uuid.UUID,
    db: DbSession,
    _: ApiKeyDep,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    original_filename: str | None = Form(default=None),
) -> PlanFile:
    p = await db.get(ProjectModel, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    storage = LocalStorageService()
    key = storage.save_bytes(data, suffix=".pdf")
    name = original_filename or file.filename or "plan.pdf"
    pf = PlanFile(
        project_id=project_id,
        storage_key=key,
        original_filename=name,
        mime_type=file.content_type or "application/pdf",
    )
    db.add(pf)
    await db.commit()
    await db.refresh(pf)
    background.add_task(run_index_plan_file, pf.id)
    return pf
