"""Livestream monitoring, recording, danmaku heat timeline, and FFmpeg highlight clipping endpoints."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.task_runner import JobContext, task_runner
from app.database import get_db
from app.engines.live_engine import (
    auto_detect_and_clip_highlights,
    record_live_room,
    slice_highlight_clip,
)
from app.models import HighlightClip, LiveRoom
from app.schemas import (
    AutoDetectHighlightsRequest,
    CreateHighlightClipRequest,
    HighlightClipOut,
    LiveRecordStartRequest,
    LiveRoomCreate,
    LiveRoomOut,
)

router = APIRouter(prefix="/live", tags=["Live & Highlights"])


def serialize_room(r: LiveRoom) -> LiveRoomOut:
    return LiveRoomOut(
        id=r.id,
        platform=r.platform,
        room_url=r.room_url,
        streamer_name=r.streamer_name,
        auto_record=r.auto_record,
        auto_clip=r.auto_clip,
        status=r.status,
        last_recording_path=r.last_recording_path,
        last_media_id=r.last_media_id,
        danmaku_timeline=json.loads(r.danmaku_json or "[]"),
        notes=r.notes,
        created_at=r.created_at,
    )


def serialize_clip(c: HighlightClip) -> HighlightClipOut:
    has_video = bool(c.file_path and Path(c.file_path).exists())
    has_thumb = bool(c.thumbnail_path and Path(c.thumbnail_path).exists())
    return HighlightClipOut(
        id=c.id,
        media_id=c.media_id,
        live_room_id=c.live_room_id,
        title=c.title,
        reason=c.reason,
        start_sec=c.start_sec,
        end_sec=c.end_sec,
        score=c.score,
        vertical=c.vertical,
        burn_subtitles=c.burn_subtitles,
        file_path=c.file_path,
        video_url=f"/api/v1/live/clips/{c.id}/stream" if has_video else "",
        thumbnail_url=f"/api/v1/live/clips/{c.id}/thumbnail" if has_thumb else "",
        status=c.status,
        created_at=c.created_at,
    )


@router.get("/rooms", response_model=list[LiveRoomOut])
async def list_live_rooms(db: AsyncSession = Depends(get_db)) -> list[LiveRoomOut]:
    rows = (await db.execute(select(LiveRoom).order_by(desc(LiveRoom.created_at)))).scalars().all()
    return [serialize_room(r) for r in rows]


@router.post("/rooms", response_model=LiveRoomOut)
async def create_live_room(req: LiveRoomCreate, db: AsyncSession = Depends(get_db)) -> LiveRoomOut:
    room = LiveRoom(
        platform=req.platform,
        room_url=req.room_url.strip(),
        streamer_name=req.streamer_name.strip(),
        auto_record=req.auto_record,
        auto_clip=req.auto_clip,
        status="monitoring" if req.auto_record else "idle",
        notes=req.notes,
    )
    db.add(room)
    await db.commit()
    await db.refresh(room)
    return serialize_room(room)


@router.post("/rooms/{room_id}/record")
async def start_room_recording(room_id: str, req: LiveRecordStartRequest) -> dict:
    job = await task_runner.create_job("live_record", f"Record Live Room {room_id}", target_id=room_id)
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=10, message="Starting livestream recorder...")
    try:
        res = await record_live_room(
            room_id,
            duration_seconds=req.duration_seconds,
            simulate_if_offline=req.simulate_if_offline,
            ctx=ctx,
        )
        await ctx.update(status="completed", progress=100, message="Recording archived", result=res)
        return res
    except ValueError as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.delete("/rooms/{room_id}")
async def delete_live_room(room_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    room = await db.get(LiveRoom, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Live room not found")
    await db.delete(room)
    await db.commit()
    return {"deleted": True, "id": room_id}


@router.get("/clips", response_model=list[HighlightClipOut])
async def list_clips(media_id: str | None = None, db: AsyncSession = Depends(get_db)) -> list[HighlightClipOut]:
    stmt = select(HighlightClip).order_by(desc(HighlightClip.created_at))
    if media_id:
        stmt = stmt.where(HighlightClip.media_id == media_id)
    rows = (await db.execute(stmt)).scalars().all()
    return [serialize_clip(c) for c in rows]


@router.post("/clips", response_model=HighlightClipOut)
async def create_clip(req: CreateHighlightClipRequest) -> HighlightClipOut:
    job = await task_runner.create_job("clip", f"Slice Clip: {req.title}", target_id=req.media_id)
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=15, message="Invoking FFmpeg highlight slicer...")
    try:
        clip = await slice_highlight_clip(
            media_id=req.media_id,
            live_room_id=req.live_room_id,
            start_sec=req.start_sec,
            end_sec=req.end_sec,
            title=req.title,
            reason=req.reason,
            vertical=req.vertical,
            burn_subtitles=req.burn_subtitles,
            ctx=ctx,
        )
        await ctx.update(status="completed", progress=100, message="Highlight clip ready", result={"clip_id": clip.id})
        return serialize_clip(clip)
    except ValueError as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/clips/auto-detect", response_model=list[HighlightClipOut])
async def auto_detect_clips(req: AutoDetectHighlightsRequest) -> list[HighlightClipOut]:
    job = await task_runner.create_job("clip", f"Auto-Clip Highlights ({req.clip_count}x)", target_id=req.media_id)
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=10, message="Scanning danmaku & pacing peaks...")
    try:
        clips = await auto_detect_and_clip_highlights(
            media_id=req.media_id,
            live_room_id=req.live_room_id,
            clip_count=req.clip_count,
            clip_duration=req.clip_duration,
            vertical=req.vertical,
            ctx=ctx,
        )
        await ctx.update(
            status="completed",
            progress=100,
            message=f"Rendered {len(clips)} highlight clips",
            result={"clip_ids": [c.id for c in clips]},
        )
        return [serialize_clip(c) for c in clips]
    except ValueError as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/clips/{clip_id}/stream")
async def stream_clip(clip_id: str, db: AsyncSession = Depends(get_db)) -> FileResponse:
    clip = await db.get(HighlightClip, clip_id)
    if not clip or not clip.file_path or not Path(clip.file_path).exists():
        raise HTTPException(status_code=404, detail="Clip file not found")
    return FileResponse(clip.file_path, media_type="video/mp4", filename=f"{clip.id}.mp4")


@router.get("/clips/{clip_id}/thumbnail")
async def get_clip_thumbnail(clip_id: str, db: AsyncSession = Depends(get_db)) -> FileResponse:
    clip = await db.get(HighlightClip, clip_id)
    if not clip or not clip.thumbnail_path or not Path(clip.thumbnail_path).exists():
        raise HTTPException(status_code=404, detail="Clip thumbnail not found")
    return FileResponse(clip.thumbnail_path, media_type="image/jpeg")


@router.delete("/clips/{clip_id}")
async def delete_clip(clip_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    clip = await db.get(HighlightClip, clip_id)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    for p in (clip.file_path, clip.thumbnail_path):
        if p and Path(p).exists():
            Path(p).unlink(missing_ok=True)
    await db.delete(clip)
    await db.commit()
    return {"deleted": True, "id": clip_id}
