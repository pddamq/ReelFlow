"""Media ingestion, URL parsing, local upload, demo generation, and full pipeline endpoints."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.task_runner import JobContext, task_runner
from app.database import get_db
from app.engines.ai_engine import analyze_viral_media
from app.engines.live_engine import auto_detect_and_clip_highlights
from app.engines.parser_engine import (
    create_demo_media_asset,
    parse_and_ingest_url,
    register_local_video,
)
from app.engines.transcribe_engine import transcribe_media
from app.models import HighlightClip, MediaAsset, new_id
from app.schemas import (
    CreateDemoMediaRequest,
    FullPipelineRequest,
    MediaAssetOut,
    ParseVideoRequest,
)

router = APIRouter(prefix="/media", tags=["Media Studio"])


def serialize_media(asset: MediaAsset) -> MediaAssetOut:
    has_video = bool(asset.file_path and Path(asset.file_path).exists())
    has_thumb = bool(asset.thumbnail_path and Path(asset.thumbnail_path).exists())
    return MediaAssetOut(
        id=asset.id,
        platform=asset.platform,
        source_url=asset.source_url,
        title=asset.title,
        author=asset.author,
        description=asset.description,
        file_path=asset.file_path,
        video_url=f"/api/v1/media/{asset.id}/stream" if has_video else "",
        thumbnail_url=f"/api/v1/media/{asset.id}/thumbnail" if has_thumb else "",
        duration=asset.duration,
        width=asset.width,
        height=asset.height,
        file_size=asset.file_size,
        stats=json.loads(asset.stats_json or "{}"),
        tags=json.loads(asset.tags_json or "[]"),
        status=asset.status,
        parser_adapter=asset.parser_adapter,
        created_at=asset.created_at,
    )


@router.get("", response_model=list[MediaAssetOut])
async def list_media(limit: int = 50, db: AsyncSession = Depends(get_db)) -> list[MediaAssetOut]:
    rows = (
        await db.execute(select(MediaAsset).order_by(desc(MediaAsset.created_at)).limit(min(200, limit)))
    ).scalars().all()
    return [serialize_media(r) for r in rows]


@router.get("/{media_id}", response_model=MediaAssetOut)
async def get_media(media_id: str, db: AsyncSession = Depends(get_db)) -> MediaAssetOut:
    asset = await db.get(MediaAsset, media_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Media asset not found")
    return serialize_media(asset)


@router.post("/parse", response_model=MediaAssetOut)
async def parse_media_url(req: ParseVideoRequest) -> MediaAssetOut:
    job = await task_runner.create_job("parse", f"Parse URL: {req.url[:48]}")
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=10, message="Starting URL parser...")
    try:
        asset = await parse_and_ingest_url(
            req.url,
            download=req.download,
            custom_title=req.custom_title,
            ctx=ctx,
        )
        await ctx.update(
            status="completed",
            progress=100,
            message=f"Parsed via {asset.parser_adapter}",
            result={"media_id": asset.id},
        )
        return serialize_media(asset)
    except ValueError as exc:
        await ctx.update(status="failed", message=str(exc), log=str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        await ctx.update(status="failed", message=str(exc), log=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/demo", response_model=MediaAssetOut)
async def create_demo_media(req: CreateDemoMediaRequest) -> MediaAssetOut:
    job = await task_runner.create_job("parse", f"Generate FFmpeg Demo: {req.title}")
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=25, message="Synthesizing playable MP4 via FFmpeg...")
    try:
        asset = await create_demo_media_asset(title=req.title, duration=req.duration)
        await ctx.update(
            status="completed",
            progress=100,
            message="Demo media ready",
            result={"media_id": asset.id},
        )
        return serialize_media(asset)
    except Exception as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/upload", response_model=MediaAssetOut)
async def upload_local_media(
    file: UploadFile = File(...),
    title: str = Form(""),
    platform: str = Form("local"),
    author: str = Form("Local Creator"),
) -> MediaAssetOut:
    settings.ensure_dirs()
    suffix = Path(file.filename or "video.mp4").suffix.lower() or ".mp4"
    if suffix not in {".mp4", ".mov", ".mkv", ".webm", ".flv", ".avi", ".m4v"}:
        raise HTTPException(status_code=400, detail=f"Unsupported video extension: {suffix}")

    target = settings.media_dir / f"{new_id('up')}{suffix}"
    with target.open("wb") as out_fh:
        shutil.copyfileobj(file.file, out_fh)

    asset = await register_local_video(
        target,
        title=title.strip() or Path(file.filename or target.name).stem,
        platform=platform,
        author=author,
        description=f"Uploaded local video ({file.filename})",
        parser_adapter="local-upload",
    )
    return serialize_media(asset)


@router.post("/{media_id}/full-pipeline")
async def run_full_pipeline(media_id: str, req: FullPipelineRequest, db: AsyncSession = Depends(get_db)) -> dict:
    """One-click end-to-end automation: Transcribe -> AI Viral Analysis -> Auto Vertical Highlight Clip."""
    asset = await db.get(MediaAsset, media_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Media asset not found")

    asset_file_path = asset.file_path
    asset_duration = float(asset.duration or 10.0)
    asset_title = asset.title

    job = await task_runner.create_job(
        "full_pipeline",
        f"One-Click AI Pipeline: {asset_title[:36]}",
        target_id=media_id,
    )

    async def _worker(ctx: JobContext) -> dict:
        await ctx.update(progress=15, message="Step 1/3: Extracting audio & transcribing subtitles...")
        tr = await transcribe_media(media_id, language="zh", ctx=ctx)

        await ctx.update(progress=50, message="Step 2/3: Running AI viral hook deconstruction & script rewrites...")
        analysis = await analyze_viral_media(
            media_id,
            target_niche=req.target_niche,
            tone=req.tone,
            ctx=ctx,
        )

        clip_ids: list[str] = []
        if req.auto_clip and asset_file_path and Path(asset_file_path).exists():
            await ctx.update(progress=75, message="Step 3/3: Slicing 9:16 vertical highlight clip via FFmpeg...")
            clips = await auto_detect_and_clip_highlights(
                media_id=media_id,
                clip_count=1,
                clip_duration=min(6.0, max(3.0, asset_duration / 2)),
                vertical=req.vertical_clip,
                ctx=ctx,
            )
            clip_ids = [c.id for c in clips]

        return {
            "media_id": media_id,
            "transcript_id": tr.id,
            "analysis_id": analysis.id,
            "clip_ids": clip_ids,
        }

    task_runner.launch(job.id, _worker)
    return {"job_id": job.id, "status": "queued", "media_id": media_id}


@router.get("/{media_id}/stream")
async def stream_media_file(media_id: str, db: AsyncSession = Depends(get_db)) -> FileResponse:
    asset = await db.get(MediaAsset, media_id)
    if not asset or not asset.file_path or not Path(asset.file_path).exists():
        raise HTTPException(status_code=404, detail="Video file not available on disk")
    return FileResponse(asset.file_path, media_type="video/mp4", filename=Path(asset.file_path).name)


@router.get("/{media_id}/thumbnail")
async def get_media_thumbnail(media_id: str, db: AsyncSession = Depends(get_db)) -> FileResponse:
    asset = await db.get(MediaAsset, media_id)
    if not asset or not asset.thumbnail_path or not Path(asset.thumbnail_path).exists():
        raise HTTPException(status_code=404, detail="Thumbnail not available")
    return FileResponse(asset.thumbnail_path, media_type="image/jpeg")


@router.delete("/{media_id}")
async def delete_media(media_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    asset = await db.get(MediaAsset, media_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Media asset not found")

    # Clean up associated highlight clip files on disk before cascade delete
    related_clips = (
        await db.execute(select(HighlightClip).where(HighlightClip.media_id == media_id))
    ).scalars().all()
    for clip in related_clips:
        for p in (clip.file_path, clip.thumbnail_path):
            if p and Path(p).exists():
                Path(p).unlink(missing_ok=True)

    for p in (asset.file_path, asset.thumbnail_path, asset.audio_path):
        if p and Path(p).exists():
            Path(p).unlink(missing_ok=True)

    await db.delete(asset)
    await db.commit()
    return {"deleted": True, "id": media_id}
