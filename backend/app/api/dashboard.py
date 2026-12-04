"""Health, Dashboard KPIs, and local engine telemetry endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import __version__
from app.core.task_runner import serialize_job
from app.database import get_db
from app.mcp.server import tool_system_status
from app.models import (
    AIAnalysis,
    AccountSession,
    HighlightClip,
    LiveRoom,
    MediaAsset,
    PipelineJob,
    PublishTask,
    Transcript,
)

router = APIRouter(tags=["Dashboard & System"])


@router.get("/health")
async def health_check() -> dict:
    return {"status": "ok", "service": "reelflow", "version": __version__}


@router.get("/dashboard/overview")
async def dashboard_overview(db: AsyncSession = Depends(get_db)) -> dict:
    media_count = (await db.execute(select(func.count(MediaAsset.id)))).scalar_one()
    transcript_count = (await db.execute(select(func.count(Transcript.id)))).scalar_one()
    analysis_count = (await db.execute(select(func.count(AIAnalysis.id)))).scalar_one()
    clip_count = (await db.execute(select(func.count(HighlightClip.id)))).scalar_one()
    live_count = (await db.execute(select(func.count(LiveRoom.id)))).scalar_one()
    account_count = (await db.execute(select(func.count(AccountSession.id)))).scalar_one()
    publish_count = (await db.execute(select(func.count(PublishTask.id)))).scalar_one()

    recent_jobs = (
        await db.execute(select(PipelineJob).order_by(desc(PipelineJob.created_at)).limit(8))
    ).scalars().all()

    engines = await tool_system_status()
    return {
        "version": __version__,
        "stats": {
            "media_assets": media_count,
            "transcripts": transcript_count,
            "ai_analyses": analysis_count,
            "highlight_clips": clip_count,
            "live_rooms": live_count,
            "accounts": account_count,
            "publish_tasks": publish_count,
        },
        "engines": engines,
        "recent_jobs": [serialize_job(j) for j in recent_jobs],
    }
