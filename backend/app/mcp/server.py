"""ReelFlow Native Model Context Protocol (MCP) Server.

Run via stdio for Claude Desktop / Cursor / Windsurf:
    python -m app.mcp.server

Also exposes `list_mcp_tools()` and `invoke_mcp_tool()` so the ReelFlow WebUI
MCP Hub can inspect schemas and invoke any MCP tool interactively in the browser.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import desc, select

from app.config import get_effective_setting
from app.core.media_utils import ffmpeg_available, ffprobe_available
from app.database import init_db, session_scope
from app.engines.ai_engine import analyze_viral_media
from app.engines.douyin_cli import (
    extract_official_video_text,
    get_douyin_cli_status,
    is_douyin_cli_installed,
    list_personal_videos,
    resolve_douyin_cli_binary,
)
from app.engines.douyin_openapi import DouyinOpenAPIClient
from app.engines.live_engine import slice_highlight_clip
from app.engines.parser_engine import (
    create_demo_media_asset,
    has_f2_installed,
    parse_and_ingest_url,
)
from app.engines.publish_engine import execute_publish_task, has_playwright_installed
from app.engines.transcribe_engine import detect_cuda_available, has_faster_whisper, transcribe_media
from app.models import MediaAsset, PublishTask


MCP_TOOL_CATALOG: list[dict[str, Any]] = [
    {
        "name": "reelflow_system_status",
        "description": "Check local ReelFlow environment readiness (FFmpeg, CUDA, faster-whisper, Playwright, LLM, Douyin OpenAPI).",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "reelflow_parse_video",
        "description": "Parse a Douyin / TikTok / Bilibili share link (or create a built-in FFmpeg demo if url='demo') into the local media studio.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Video share link or 'demo'"},
                "download": {"type": "boolean", "default": True},
            },
            "required": ["url"],
        },
    },
    {
        "name": "reelflow_list_media",
        "description": "List locally stored media assets with IDs, titles, platforms, and durations.",
        "parameters": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 20}},
            "required": [],
        },
    },
    {
        "name": "reelflow_transcribe_media",
        "description": "Extract audio via FFmpeg and transcribe speech into timestamped segments and SRT subtitles.",
        "parameters": {
            "type": "object",
            "properties": {
                "media_id": {"type": "string", "description": "MediaAsset ID"},
                "language": {"type": "string", "default": "zh"},
            },
            "required": ["media_id"],
        },
    },
    {
        "name": "reelflow_analyze_viral",
        "description": "Deconstruct the video's Golden 3-Second hook, retention storyboard, viral score, and generate 3 rewritten scripts.",
        "parameters": {
            "type": "object",
            "properties": {
                "media_id": {"type": "string", "description": "MediaAsset ID"},
                "target_niche": {"type": "string", "default": "科技与AI工具"},
                "tone": {"type": "string", "default": "干货犀利"},
            },
            "required": ["media_id"],
        },
    },
    {
        "name": "reelflow_clip_highlight",
        "description": "Slice a real MP4 highlight segment (optionally 9:16 vertical) via FFmpeg.",
        "parameters": {
            "type": "object",
            "properties": {
                "media_id": {"type": "string"},
                "start_sec": {"type": "number", "default": 0},
                "end_sec": {"type": "number", "default": 6},
                "vertical": {"type": "boolean", "default": True},
                "title": {"type": "string", "default": "AI 高光切片"},
            },
            "required": ["media_id", "start_sec", "end_sec"],
        },
    },
    {
        "name": "reelflow_schedule_publish",
        "description": "Schedule or trigger a multi-platform publishing task (Douyin, Xiaohongshu, Bilibili, Kuaishou, Channels, TikTok).",
        "parameters": {
            "type": "object",
            "properties": {
                "media_id": {"type": "string"},
                "platform": {"type": "string", "default": "douyin"},
                "title": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}, "default": []},
                "scheduled_at": {"type": "string", "default": ""},
                "publish_now": {"type": "boolean", "default": False},
            },
            "required": ["media_id", "title"],
        },
    },
    {
        "name": "reelflow_douyin_oauth_url",
        "description": "Generate an official compliant Douyin Open Platform OAuth 2.0 authorization URL (Enterprise / Blue-V).",
        "parameters": {
            "type": "object",
            "properties": {
                "scopes": {
                    "type": "string",
                    "default": "user_info,video.create.bind,video.list.bind,video.data.bind",
                }
            },
            "required": [],
        },
    },
    {
        "name": "reelflow_douyin_cli_status",
        "description": "Inspect official `douyin-open-cli` (Dec 2026 personal account CLI) installation, version, and OAuth login status.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "reelflow_douyin_cli_video_text",
        "description": "Call official `douyin-open-cli video text` to extract high-accuracy spoken transcript directly from a Douyin URL or aweme_id.",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Douyin video URL or aweme_id"},
            },
            "required": ["target"],
        },
    },
    {
        "name": "reelflow_douyin_cli_videos",
        "description": "List published personal videos via official `douyin-open-cli video list` for AI analytics & review.",
        "parameters": {
            "type": "object",
            "properties": {"count": {"type": "integer", "default": 10}},
            "required": [],
        },
    },
]


def list_mcp_tools() -> list[dict[str, Any]]:
    return MCP_TOOL_CATALOG


async def tool_system_status() -> dict[str, Any]:
    client = DouyinOpenAPIClient()
    cli_bin = resolve_douyin_cli_binary()
    return {
        "service": "ReelFlow Local-First AI Short-Video Studio",
        "ffmpeg": ffmpeg_available(),
        "ffprobe": ffprobe_available(),
        "cuda_gpu": detect_cuda_available(),
        "faster_whisper_installed": has_faster_whisper(),
        "playwright_installed": has_playwright_installed(),
        "f2_parser_installed": has_f2_installed(),
        "external_parser_api_configured": bool(get_effective_setting("parser_api_url")),
        "llm_configured": bool(get_effective_setting("llm_api_key"))
        or str(get_effective_setting("llm_provider")).lower() == "ollama",
        "llm_provider": get_effective_setting("llm_provider"),
        "llm_model": get_effective_setting("llm_model"),
        "douyin_cli_installed": is_douyin_cli_installed(),
        "douyin_cli_binary": str(cli_bin) if cli_bin else "",
        "douyin_openapi_configured": client.is_configured,
    }


async def tool_parse_video(url: str, download: bool = True) -> dict[str, Any]:
    if url.strip().lower() == "demo":
        asset = await create_demo_media_asset()
    else:
        asset = await parse_and_ingest_url(url, download=download)
    return {
        "id": asset.id,
        "platform": asset.platform,
        "title": asset.title,
        "duration": asset.duration,
        "status": asset.status,
        "parser_adapter": asset.parser_adapter,
        "file_path": asset.file_path,
    }


async def tool_list_media(limit: int = 20) -> dict[str, Any]:
    async with session_scope() as session:
        rows = (
            await session.execute(select(MediaAsset).order_by(desc(MediaAsset.created_at)).limit(min(100, limit)))
        ).scalars().all()
    return {
        "count": len(rows),
        "items": [
            {
                "id": r.id,
                "platform": r.platform,
                "title": r.title,
                "duration": r.duration,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }


async def tool_transcribe_media(media_id: str, language: str = "zh") -> dict[str, Any]:
    tr = await transcribe_media(media_id, language=language)
    return {
        "transcript_id": tr.id,
        "media_id": tr.media_id,
        "engine": tr.engine,
        "model_name": tr.model_name,
        "full_text": tr.full_text,
        "segments_count": len(json.loads(tr.segments_json or "[]")),
        "srt_preview": tr.srt_text[:500],
    }


async def tool_analyze_viral(
    media_id: str,
    target_niche: str = "科技与AI工具",
    tone: str = "干货犀利",
) -> dict[str, Any]:
    analysis = await analyze_viral_media(media_id, target_niche=target_niche, tone=tone)
    return {
        "analysis_id": analysis.id,
        "media_id": analysis.media_id,
        "provider": analysis.provider,
        "model_name": analysis.model_name,
        "viral_score": analysis.viral_score,
        "scores": json.loads(analysis.scores_json or "{}"),
        "summary": analysis.summary,
        "golden_3s": json.loads(analysis.golden_3s_json or "{}"),
        "rewrites": json.loads(analysis.rewrites_json or "[]"),
        "titles": json.loads(analysis.titles_json or "[]"),
        "hashtags": json.loads(analysis.hashtags_json or "[]"),
    }


async def tool_clip_highlight(
    media_id: str,
    start_sec: float,
    end_sec: float,
    vertical: bool = True,
    title: str = "AI 高光切片",
) -> dict[str, Any]:
    clip = await slice_highlight_clip(
        media_id=media_id,
        start_sec=start_sec,
        end_sec=end_sec,
        vertical=vertical,
        title=title,
    )
    return {
        "clip_id": clip.id,
        "media_id": clip.media_id,
        "title": clip.title,
        "start_sec": clip.start_sec,
        "end_sec": clip.end_sec,
        "vertical": clip.vertical,
        "file_path": clip.file_path,
        "status": clip.status,
    }


async def tool_schedule_publish(
    media_id: str,
    title: str,
    platform: str = "douyin",
    tags: list[str] | None = None,
    scheduled_at: str = "",
    publish_now: bool = False,
) -> dict[str, Any]:
    sched_dt = None
    if scheduled_at:
        sched_dt = datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
        if sched_dt.tzinfo is None:
            sched_dt = sched_dt.replace(tzinfo=timezone.utc)

    async with session_scope() as session:
        task = PublishTask(
            media_id=media_id,
            platform=platform,
            channel_mode="local_browser",
            title=title,
            tags_json=json.dumps(tags or [], ensure_ascii=False),
            scheduled_at=sched_dt,
            status="scheduled",
        )
        session.add(task)
        await session.flush()
        task_id = task.id

    if publish_now:
        exec_res = await execute_publish_task(task_id)
        return exec_res

    return {
        "task_id": task_id,
        "media_id": media_id,
        "platform": platform,
        "title": title,
        "status": "scheduled",
        "scheduled_at": sched_dt.isoformat() if sched_dt else None,
    }


async def tool_douyin_oauth_url(
    scopes: str = "user_info,video.create.bind,video.list.bind,video.data.bind",
) -> dict[str, Any]:
    client = DouyinOpenAPIClient()
    return {
        "configured": client.is_configured,
        "oauth_url": client.build_oauth_url(scopes=scopes),
        "scopes": scopes,
    }


async def tool_douyin_cli_status() -> dict[str, Any]:
    return await get_douyin_cli_status()


async def tool_douyin_cli_video_text(target: str) -> dict[str, Any]:
    return await extract_official_video_text(target)


async def tool_douyin_cli_videos(count: int = 10) -> dict[str, Any]:
    return await list_personal_videos(count=count)


async def invoke_mcp_tool(tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Unified dispatcher used by both the WebUI MCP Hub and the stdio MCP server."""
    args = arguments or {}
    handlers = {
        "reelflow_system_status": lambda a: tool_system_status(),
        "reelflow_parse_video": lambda a: tool_parse_video(url=a["url"], download=bool(a.get("download", True))),
        "reelflow_list_media": lambda a: tool_list_media(limit=int(a.get("limit", 20))),
        "reelflow_transcribe_media": lambda a: tool_transcribe_media(
            media_id=a["media_id"], language=str(a.get("language", "zh"))
        ),
        "reelflow_analyze_viral": lambda a: tool_analyze_viral(
            media_id=a["media_id"],
            target_niche=str(a.get("target_niche", "科技与AI工具")),
            tone=str(a.get("tone", "干货犀利")),
        ),
        "reelflow_clip_highlight": lambda a: tool_clip_highlight(
            media_id=a["media_id"],
            start_sec=float(a.get("start_sec", 0)),
            end_sec=float(a.get("end_sec", 6)),
            vertical=bool(a.get("vertical", True)),
            title=str(a.get("title", "AI 高光切片")),
        ),
        "reelflow_schedule_publish": lambda a: tool_schedule_publish(
            media_id=a["media_id"],
            title=a["title"],
            platform=str(a.get("platform", "douyin")),
            tags=list(a.get("tags") or []),
            scheduled_at=str(a.get("scheduled_at", "")),
            publish_now=bool(a.get("publish_now", False)),
        ),
        "reelflow_douyin_oauth_url": lambda a: tool_douyin_oauth_url(
            scopes=str(a.get("scopes", "user_info,video.create.bind,video.list.bind,video.data.bind"))
        ),
        "reelflow_douyin_cli_status": lambda a: tool_douyin_cli_status(),
        "reelflow_douyin_cli_video_text": lambda a: tool_douyin_cli_video_text(target=a["target"]),
        "reelflow_douyin_cli_videos": lambda a: tool_douyin_cli_videos(count=int(a.get("count", 10))),
    }
    if tool_name not in handlers:
        raise ValueError(f"Unknown MCP tool: {tool_name}")
    return await handlers[tool_name](args)


def create_fastmcp_server():
    """Build an official MCP server instance compatible with both mcp 2.x (MCPServer) and mcp 1.x (FastMCP)."""
    try:
        from mcp.server.mcpserver import MCPServer as ServerClass  # type: ignore
    except ImportError:
        from mcp.server.fastmcp import FastMCP as ServerClass  # type: ignore

    mcp = ServerClass("ReelFlow")

    @mcp.tool()
    async def reelflow_system_status() -> str:
        """Check local ReelFlow environment readiness (FFmpeg, Whisper, LLM, Playwright, Douyin OpenAPI)."""
        await init_db()
        return json.dumps(await tool_system_status(), ensure_ascii=False, indent=2)

    @mcp.tool()
    async def reelflow_parse_video(url: str, download: bool = True) -> str:
        """Parse a Douyin/TikTok/Bilibili URL (or 'demo') into the local ReelFlow media library."""
        await init_db()
        return json.dumps(await tool_parse_video(url=url, download=download), ensure_ascii=False, indent=2)

    @mcp.tool()
    async def reelflow_list_media(limit: int = 20) -> str:
        """List local media assets with IDs, durations, and statuses."""
        await init_db()
        return json.dumps(await tool_list_media(limit=limit), ensure_ascii=False, indent=2)

    @mcp.tool()
    async def reelflow_transcribe_media(media_id: str, language: str = "zh") -> str:
        """Extract audio with FFmpeg and transcribe into timestamped segments and SRT."""
        await init_db()
        return json.dumps(await tool_transcribe_media(media_id=media_id, language=language), ensure_ascii=False, indent=2)

    @mcp.tool()
    async def reelflow_analyze_viral(
        media_id: str,
        target_niche: str = "科技与AI工具",
        tone: str = "干货犀利",
    ) -> str:
        """Deconstruct viral hook, storyboard, score, and generate 3 rewritten scripts."""
        await init_db()
        return json.dumps(
            await tool_analyze_viral(media_id=media_id, target_niche=target_niche, tone=tone),
            ensure_ascii=False,
            indent=2,
        )

    @mcp.tool()
    async def reelflow_clip_highlight(
        media_id: str,
        start_sec: float,
        end_sec: float,
        vertical: bool = True,
        title: str = "AI 高光切片",
    ) -> str:
        """Slice a real MP4 highlight clip via FFmpeg."""
        await init_db()
        return json.dumps(
            await tool_clip_highlight(
                media_id=media_id,
                start_sec=start_sec,
                end_sec=end_sec,
                vertical=vertical,
                title=title,
            ),
            ensure_ascii=False,
            indent=2,
        )

    @mcp.tool()
    async def reelflow_schedule_publish(
        media_id: str,
        title: str,
        platform: str = "douyin",
        tags: list[str] | None = None,
        scheduled_at: str = "",
        publish_now: bool = False,
    ) -> str:
        """Schedule or immediately dispatch a multi-platform publishing task."""
        await init_db()
        return json.dumps(
            await tool_schedule_publish(
                media_id=media_id,
                title=title,
                platform=platform,
                tags=tags,
                scheduled_at=scheduled_at,
                publish_now=publish_now,
            ),
            ensure_ascii=False,
            indent=2,
        )

    @mcp.tool()
    async def reelflow_douyin_oauth_url(
        scopes: str = "user_info,video.create.bind,video.list.bind,video.data.bind",
    ) -> str:
        """Generate an official Douyin Open Platform OAuth 2.0 authorization URL."""
        await init_db()
        return json.dumps(await tool_douyin_oauth_url(scopes=scopes), ensure_ascii=False, indent=2)

    @mcp.tool()
    async def reelflow_douyin_cli_status() -> str:
        """Inspect official douyin-open-cli installation, version, and personal account OAuth status."""
        await init_db()
        return json.dumps(await tool_douyin_cli_status(), ensure_ascii=False, indent=2)

    @mcp.tool()
    async def reelflow_douyin_cli_video_text(target: str) -> str:
        """Extract high-accuracy spoken transcript directly via official `douyin-open-cli video text`."""
        await init_db()
        return json.dumps(await tool_douyin_cli_video_text(target=target), ensure_ascii=False, indent=2)

    @mcp.tool()
    async def reelflow_douyin_cli_videos(count: int = 10) -> str:
        """List published personal videos via official `douyin-open-cli video list`."""
        await init_db()
        return json.dumps(await tool_douyin_cli_videos(count=count), ensure_ascii=False, indent=2)

    @mcp.resource("reelflow://status")
    async def status_resource() -> str:
        await init_db()
        return json.dumps(await tool_system_status(), ensure_ascii=False, indent=2)

    @mcp.resource("reelflow://media")
    async def media_resource() -> str:
        await init_db()
        return json.dumps(await tool_list_media(limit=20), ensure_ascii=False, indent=2)

    return mcp


def main() -> None:
    server = create_fastmcp_server()
    server.run()


if __name__ == "__main__":
    main()
