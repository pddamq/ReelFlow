"""Multi-strategy short-video link parser & local media importer.

Adapter priority (all Apache-2.0 / MIT compatible):
1. Self-hosted Evil0ctal/Douyin_TikTok_Download_API (if PARSER_API_URL is configured)
2. Direct downloadable video URL (.mp4 / .mov / .webm) via httpx streaming
3. Built-in short-link expander & HTML metadata inspector (Douyin / TikTok / Bilibili)
"""

from __future__ import annotations

import html
import importlib.util
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import get_effective_setting, settings
from app.core.media_utils import extract_thumbnail, generate_demo_video, probe_media
from app.core.task_runner import JobContext
from app.database import session_scope
from app.models import MediaAsset, new_id


URL_REGEX = re.compile(r"https?://[^\s<>'\"）)】，。！？]+", re.IGNORECASE)
TITLE_REGEX = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/128.0.0.0 Safari/537.36"
)


def extract_clean_url(raw_text: str) -> str:
    """Extract the first URL from a Douyin/TikTok share text or direct link."""
    match = URL_REGEX.search(raw_text.strip())
    return match.group(0) if match else raw_text.strip()


def detect_platform(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if "douyin.com" in host or "iesdouyin.com" in host:
        return "douyin"
    if "tiktok.com" in host:
        return "tiktok"
    if "bilibili.com" in host or "b23.tv" in host:
        return "bilibili"
    if "xiaohongshu.com" in host or "xhslink.com" in host:
        return "xiaohongshu"
    if "kuaishou.com" in host:
        return "kuaishou"
    return "web"


def has_f2_installed() -> bool:
    return importlib.util.find_spec("f2") is not None


async def _query_external_parser_api(url: str, timeout: int) -> dict[str, Any] | None:
    """Query Evil0ctal/Douyin_TikTok_Download_API compatible endpoint with graceful fallback."""
    base = str(get_effective_setting("parser_api_url") or "").strip().rstrip("/")
    if not base:
        return None

    endpoint = f"{base}/api/hybrid/video_data"
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(endpoint, params={"url": url, "minimal": "false"})
            if resp.status_code != 200:
                return None
            payload = resp.json()
    except Exception:
        return None

    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return None

    # Normalize Douyin/TikTok/Bilibili fields across API versions
    title = (
        data.get("desc")
        or data.get("title")
        or data.get("aweme_detail", {}).get("desc")
        or "Parsed Video"
    )
    author_obj = data.get("author") or {}
    author = (
        author_obj.get("nickname")
        or author_obj.get("unique_id")
        or data.get("owner", {}).get("name")
        or "Creator"
    )
    video_data = data.get("video_data") or data.get("video") or {}
    download_url = (
        video_data.get("nwm_video_url_HQ")
        or video_data.get("nwm_video_url")
        or video_data.get("wm_video_url")
        or ""
    )
    if not download_url and isinstance(video_data.get("play_addr"), dict):
        urls = video_data["play_addr"].get("url_list") or []
        download_url = urls[0] if urls else ""

    stats = data.get("statistics") or {}
    return {
        "title": str(title)[:240],
        "author": str(author)[:120],
        "description": str(title),
        "download_url": download_url,
        "stats": {
            "likes": int(stats.get("digg_count") or stats.get("like_count") or 0),
            "comments": int(stats.get("comment_count") or 0),
            "shares": int(stats.get("share_count") or 0),
            "plays": int(stats.get("play_count") or 0),
        },
        "adapter": "douyin-tiktok-download-api",
    }


async def _download_stream(url: str, target_path: Path, timeout: int = 60) -> bool:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": USER_AGENT}
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
            async with client.stream("GET", url) as resp:
                if resp.status_code != 200:
                    return False
                ctype = resp.headers.get("content-type", "").lower()
                if "text/html" in ctype:
                    return False
                with target_path.open("wb") as fh:
                    async for chunk in resp.aiter_bytes(65536):
                        fh.write(chunk)
        return target_path.exists() and target_path.stat().st_size > 1024
    except Exception:
        if target_path.exists():
            target_path.unlink(missing_ok=True)
        return False


async def _inspect_webpage_metadata(url: str, timeout: int = 15) -> dict[str, Any]:
    headers = {"User-Agent": USER_AGENT}
    result: dict[str, Any] = {
        "final_url": url,
        "title": "",
        "description": "",
        "is_direct_video": False,
    }
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
            resp = await client.get(url)
            result["final_url"] = str(resp.url)
            ctype = resp.headers.get("content-type", "").lower()
            if "video/" in ctype or str(resp.url).lower().split("?")[0].endswith((".mp4", ".mov", ".webm")):
                result["is_direct_video"] = True
                return result
            text = resp.text[:40000]
            m = TITLE_REGEX.search(text)
            if m:
                clean = html.unescape(re.sub(r"\s+", " ", m.group(1)).strip())
                result["title"] = clean[:200]
    except Exception:
        pass
    return result


async def parse_and_ingest_url(
    raw_url: str,
    *,
    download: bool = True,
    custom_title: str | None = None,
    ctx: JobContext | None = None,
) -> MediaAsset:
    """Parse a video share URL and persist a MediaAsset record."""
    settings.ensure_dirs()
    clean_url = extract_clean_url(raw_url)
    parsed_scheme = urlparse(clean_url).scheme.lower()
    if parsed_scheme not in ("http", "https"):
        raise ValueError("Please provide a valid http:// or https:// video link or share text.")
    platform = detect_platform(clean_url)
    timeout = int(get_effective_setting("parser_timeout") or 30)
    asset_id = new_id("med")

    if ctx:
        await ctx.update(progress=15, message=f"Detected {platform} link", log=f"Parsing URL: {clean_url}")

    title = custom_title or f"{platform.capitalize()} Video {asset_id[-6:]}"
    author = "Creator"
    description = ""
    stats: dict[str, Any] = {"likes": 0, "comments": 0, "shares": 0, "plays": 0}
    adapter = "builtin-httpx"
    file_path = ""
    thumb_path = ""
    status = "ready"
    download_target = settings.media_dir / f"{asset_id}.mp4"

    # 1) External Douyin_TikTok_Download_API adapter (Apache-2.0 sidecar)
    ext_data = await _query_external_parser_api(clean_url, timeout)
    if ext_data:
        adapter = ext_data["adapter"]
        title = custom_title or ext_data["title"]
        author = ext_data["author"]
        description = ext_data["description"]
        stats = ext_data["stats"]
        if ctx:
            await ctx.update(progress=45, message="Metadata fetched via external parser API", log=f"Title: {title}")
        if download and ext_data.get("download_url"):
            ok = await _download_stream(ext_data["download_url"], download_target, timeout=max(60, timeout))
            if ok:
                file_path = str(download_target)
    else:
        # 2) Direct video URL or webpage metadata probe
        meta = await _inspect_webpage_metadata(clean_url, timeout=min(15, timeout))
        if meta.get("title") and not custom_title:
            title = meta["title"]
        if download and meta.get("is_direct_video"):
            if ctx:
                await ctx.update(progress=50, message="Downloading direct video stream...")
            ok = await _download_stream(meta["final_url"], download_target, timeout=max(60, timeout))
            if ok:
                file_path = str(download_target)
                adapter = "direct-http-stream"

    if not file_path:
        # Store metadata cleanly and note how to enable full watermark-free download
        if not description:
            description = (
                f"Source link captured ({platform}). Configure PARSER_API_URL in Settings "
                f"(e.g. Evil0ctal/Douyin_TikTok_Download_API via `docker compose --profile full up -d`) "
                f"to automatically fetch watermark-free video streams, or upload the local MP4 directly."
            )
        status = "metadata_only"

    # Probe local video and extract thumbnail if downloaded
    probe_info = {"duration": 0.0, "width": 0, "height": 0, "file_size": 0}
    if file_path:
        if ctx:
            await ctx.update(progress=80, message="Probing video & generating thumbnail via FFmpeg...")
        probe_info = await probe_media(Path(file_path))
        thumb_file = settings.thumbs_dir / f"{asset_id}.jpg"
        if await extract_thumbnail(Path(file_path), thumb_file, at_sec=min(1.5, probe_info["duration"] / 3)):
            thumb_path = str(thumb_file)

    async with session_scope() as session:
        asset = MediaAsset(
            id=asset_id,
            platform=platform,
            source_url=clean_url,
            title=title,
            author=author,
            description=description,
            file_path=file_path,
            thumbnail_path=thumb_path,
            duration=probe_info["duration"],
            width=probe_info["width"],
            height=probe_info["height"],
            file_size=probe_info["file_size"],
            stats_json=json.dumps(stats, ensure_ascii=False),
            tags_json=json.dumps([platform, "reelflow"], ensure_ascii=False),
            status=status,
            parser_adapter=adapter,
        )
        session.add(asset)
        await session.flush()
        return asset


async def register_local_video(
    file_path: Path,
    *,
    title: str,
    platform: str = "local",
    author: str = "Local Creator",
    description: str = "",
    source_url: str = "",
    parser_adapter: str = "local-upload",
) -> MediaAsset:
    """Inspect a local video file with FFprobe/FFmpeg and save as MediaAsset."""
    settings.ensure_dirs()
    asset_id = new_id("med")
    probe_info = await probe_media(file_path)
    thumb_file = settings.thumbs_dir / f"{asset_id}.jpg"
    thumb_path = ""
    if await extract_thumbnail(file_path, thumb_file, at_sec=min(1.0, max(0.0, probe_info["duration"] / 3))):
        thumb_path = str(thumb_file)

    async with session_scope() as session:
        asset = MediaAsset(
            id=asset_id,
            platform=platform,
            source_url=source_url,
            title=title,
            author=author,
            description=description,
            file_path=str(file_path),
            thumbnail_path=thumb_path,
            duration=probe_info["duration"],
            width=probe_info["width"],
            height=probe_info["height"],
            file_size=probe_info["file_size"],
            stats_json=json.dumps({"likes": 0, "comments": 0, "shares": 0, "plays": 0}),
            tags_json=json.dumps([platform, "studio"], ensure_ascii=False),
            status="ready",
            parser_adapter=parser_adapter,
        )
        session.add(asset)
        await session.flush()
        return asset


async def create_demo_media_asset(title: str = "AI 短视频爆款拆解测试样例", duration: int = 14) -> MediaAsset:
    """Synthesize a real playable MP4 with FFmpeg so users can test the full pipeline immediately."""
    settings.ensure_dirs()
    asset_id = new_id("med")
    out_mp4 = settings.media_dir / f"{asset_id}_demo.mp4"
    ok, msg = await generate_demo_video(out_mp4, duration=duration)
    if not ok:
        raise RuntimeError(f"Unable to generate demo video: {msg}")

    return await register_local_video(
        out_mp4,
        title=title,
        platform="douyin",
        author="ReelFlow Demo Studio",
        description="Built-in FFmpeg demo video with real video & audio streams for testing transcribe, AI viral deconstruction, vertical clipping, and publishing.",
        source_url="https://v.douyin.com/reelflow-demo/",
        parser_adapter="ffmpeg-demo-generator",
    )
