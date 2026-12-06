"""Official Douyin Open CLI (`douyin-open-cli`) REST API routes."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.task_runner import JobContext, task_runner
from app.database import session_scope
from app.engines.douyin_cli import (
    begin_cli_qr_login,
    complete_cli_qr_login,
    extract_official_video_text,
    fetch_avatar_profile,
    fetch_user_history,
    fetch_user_overview,
    get_douyin_cli_status,
    install_official_douyin_cli,
    list_personal_videos,
    list_video_comments,
    logout_cli,
    reply_video_comment,
)
from app.engines.transcribe_engine import build_srt
from app.models import MediaAsset, Transcript, new_id

router = APIRouter(prefix="/douyin-cli", tags=["Official Douyin CLI"])


class VideoTextRequest(BaseModel):
    target: str = Field(..., min_length=3, description="Douyin share URL or aweme_id")
    import_to_studio: bool = Field(
        True,
        description="Save extracted transcript into local Media Studio so you can launch AI Viral Deconstruction immediately",
    )
    custom_title: str = ""


class CommentReplyRequest(BaseModel):
    item_id: str = Field(..., min_length=1)
    comment_id: str = ""
    content: str = Field(..., min_length=1, max_length=300)
    dry_run: bool = True
    confirm: bool = False


@router.get("/status")
async def douyin_cli_status() -> dict[str, Any]:
    return await get_douyin_cli_status()


@router.post("/install")
async def douyin_cli_install() -> dict[str, Any]:
    job = await task_runner.create_job("douyin_cli", "Install Official douyin-open-cli")
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=20, message="Running official Douyin CLI installer...")
    res = await install_official_douyin_cli()
    if res.get("ok"):
        await ctx.update(status="completed", progress=100, message="Official douyin-open-cli installed", result=res)
    else:
        await ctx.update(status="failed", message=res.get("error") or res.get("stderr") or "Install failed", result=res)
    return res


@router.post("/auth/begin")
async def douyin_cli_auth_begin() -> dict[str, Any]:
    return await begin_cli_qr_login()


@router.post("/auth/complete")
async def douyin_cli_auth_complete() -> dict[str, Any]:
    return await complete_cli_qr_login()


@router.post("/auth/logout")
async def douyin_cli_auth_logout() -> dict[str, Any]:
    return await logout_cli()


@router.get("/profile")
async def douyin_cli_profile() -> dict[str, Any]:
    return await fetch_user_overview()


@router.get("/videos")
async def douyin_cli_videos(count: int = Query(10, ge=1, le=50)) -> dict[str, Any]:
    return await list_personal_videos(count=count)


@router.post("/video/text")
async def douyin_cli_video_text(req: VideoTextRequest) -> dict[str, Any]:
    try:
        res = await extract_official_video_text(req.target)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    imported_media_id = ""
    imported_transcript_id = ""
    if req.import_to_studio and res.get("ok") and res.get("text"):
        asset_id = new_id("med")
        title = req.custom_title.strip() or f"[官方CLI逐字稿] {req.target[:40]}"
        segs = res.get("segments") or []
        srt_text = build_srt(segs)
        async with session_scope() as session:
            asset = MediaAsset(
                id=asset_id,
                platform="douyin",
                source_url=req.target.strip(),
                title=title,
                author="Douyin Official CLI",
                description="Imported via official douyin-open-cli `video text` command.",
                status="metadata_only",
                parser_adapter="douyin-open-cli",
                tags_json=json.dumps(["douyin", "douyin-open-cli"], ensure_ascii=False),
            )
            session.add(asset)
            await session.flush()

            tr = Transcript(
                media_id=asset_id,
                language="zh",
                engine="douyin-open-cli (official video text)",
                model_name="douyin-official",
                full_text=res["text"],
                segments_json=json.dumps(segs, ensure_ascii=False),
                srt_text=srt_text,
            )
            session.add(tr)
            await session.flush()
            imported_media_id = asset_id
            imported_transcript_id = tr.id

    return {
        **res,
        "imported_media_id": imported_media_id,
        "imported_transcript_id": imported_transcript_id,
    }


@router.get("/comments")
async def douyin_cli_comments(
    item_id: str = Query(..., min_length=1),
    count: int = Query(20, ge=1, le=50),
) -> dict[str, Any]:
    try:
        return await list_video_comments(item_id=item_id, count=count)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/comments/reply")
async def douyin_cli_reply_comment(req: CommentReplyRequest) -> dict[str, Any]:
    return await reply_video_comment(
        item_id=req.item_id,
        comment_id=req.comment_id,
        content=req.content,
        dry_run=req.dry_run,
        confirm=req.confirm,
    )


@router.get("/history/{kind}")
async def douyin_cli_history(
    kind: str,
    count: int = Query(20, ge=1, le=50),
) -> dict[str, Any]:
    try:
        return await fetch_user_history(kind=kind, count=count)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/avatar")
async def douyin_cli_avatar() -> dict[str, Any]:
    return await fetch_avatar_profile()
