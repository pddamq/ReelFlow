"""Real-time Pipeline Job inspection endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.task_runner import serialize_job
from app.database import get_db
from app.models import PipelineJob
from app.schemas import PipelineJobOut

router = APIRouter(prefix="/jobs", tags=["Pipeline Jobs"])


@router.get("", response_model=list[PipelineJobOut])
async def list_jobs(limit: int = 40, db: AsyncSession = Depends(get_db)) -> list[PipelineJobOut]:
    rows = (
        await db.execute(select(PipelineJob).order_by(desc(PipelineJob.created_at)).limit(min(100, limit)))
    ).scalars().all()
    return [PipelineJobOut(**serialize_job(j)) for j in rows]


@router.get("/{job_id}", response_model=PipelineJobOut)
async def get_job(job_id: str, db: AsyncSession = Depends(get_db)) -> PipelineJobOut:
    job = await db.get(PipelineJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return PipelineJobOut(**serialize_job(job))
