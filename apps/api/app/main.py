from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import (
    audit,
    equipment,
    estimates,
    exceptions,
    jobs,
    layouts,
    labor,
    projects,
    sheets,
    templates,
    uploads,
    vendor_quotes,
)

app = FastAPI(title="Multifamily HVAC Estimator API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    projects.router,
    uploads.router,
    jobs.router,
    sheets.router,
    layouts.router,
    equipment.router,
    templates.router,
    labor.router,
    vendor_quotes.router,
    estimates.router,
    exceptions.router,
    audit.router,
):
    app.include_router(router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
