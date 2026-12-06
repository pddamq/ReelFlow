"""Root API v1 router aggregating all sub-routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api import ai, dashboard, douyin_cli, jobs, live, media, publish, settings

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(dashboard.router)
api_router.include_router(douyin_cli.router)
api_router.include_router(media.router)
api_router.include_router(ai.router)
api_router.include_router(live.router)
api_router.include_router(publish.router)
api_router.include_router(jobs.router)
api_router.include_router(settings.router)
