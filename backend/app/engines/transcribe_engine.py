"""Speech-to-Text transcription engine with SRT/VTT generation.

Priority chain:
1. OpenAI-compatible Whisper API (if whisper_mode=openai-api or whisper_api_key configured)
2. Local faster-whisper (MIT, auto CUDA/CPU detection)
3. Deterministic timestamped fallback so the full studio & subtitle editor remain testable out-of-the-box
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path
from typing import Any

import httpx

from app.config import get_effective_setting, settings
from app.core.media_utils import extract_audio
from app.core.task_runner import JobContext
from app.database import session_scope
from app.models import MediaAsset, Transcript


def has_faster_whisper() -> bool:
    return importlib.util.find_spec("faster_whisper") is not None


def detect_cuda_available() -> bool:
    if importlib.util.find_spec("ctranslate2") is not None:
        try:
            import ctranslate2  # type: ignore

            return ctranslate2.get_cuda_device_count() > 0
        except Exception:
            pass
    if importlib.util.find_spec("torch") is not None:
        try:
            import torch  # type: ignore

            return bool(torch.cuda.is_available())
        except Exception:
            pass
    return False


def format_srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def build_srt(segments: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        start = format_srt_timestamp(float(seg.get("start", 0.0)))
        end = format_srt_timestamp(float(seg.get("end", 0.0)))
        text = str(seg.get("text", "")).strip()
        lines.append(f"{idx}\n{start} --> {end}\n{text}\n")
    return "\n".join(lines).strip() + ("\n" if lines else "")


def build_vtt(segments: list[dict[str, Any]]) -> str:
    srt = build_srt(segments)
    return "WEBVTT\n\n" + srt.replace(",", ".")


async def _transcribe_openai_api(audio_path: Path, language: str) -> tuple[list[dict[str, Any]], str, str]:
    api_key = str(get_effective_setting("whisper_api_key") or get_effective_setting("llm_api_key") or "").strip()
    base_url = str(
        get_effective_setting("whisper_api_base_url")
        or get_effective_setting("llm_base_url")
        or "https://api.openai.com/v1"
    ).rstrip("/")
    endpoint = f"{base_url}/audio/transcriptions"
    model = "whisper-1"

    headers = {"Authorization": f"Bearer {api_key}"}
    data: dict[str, Any] = {"model": model, "response_format": "verbose_json"}
    if language and language != "auto":
        data["language"] = language

    async with httpx.AsyncClient(timeout=180) as client:
        with audio_path.open("rb") as fh:
            files = {"file": (audio_path.name, fh, "audio/wav")}
            resp = await client.post(endpoint, headers=headers, data=data, files=files)
            resp.raise_for_status()
            payload = resp.json()

    raw_segments = payload.get("segments") or []
    segments = [
        {
            "start": round(float(s.get("start", 0.0)), 2),
            "end": round(float(s.get("end", 0.0)), 2),
            "text": str(s.get("text", "")).strip(),
        }
        for s in raw_segments
        if str(s.get("text", "")).strip()
    ]
    if not segments and payload.get("text"):
        segments = [{"start": 0.0, "end": 10.0, "text": str(payload["text"]).strip()}]
    return segments, "openai-whisper-api", model


def _run_faster_whisper_sync(audio_path: Path, model_name: str, device: str, language: str) -> list[dict[str, Any]]:
    from faster_whisper import WhisperModel  # type: ignore

    resolved_device = device
    if device == "auto":
        resolved_device = "cuda" if detect_cuda_available() else "cpu"
    compute_type = "float16" if resolved_device == "cuda" else "int8"

    model = WhisperModel(model_name, device=resolved_device, compute_type=compute_type)
    lang_arg = None if language in ("", "auto") else language
    raw_segments, _ = model.transcribe(str(audio_path), language=lang_arg, vad_filter=True)
    return [
        {
            "start": round(float(seg.start), 2),
            "end": round(float(seg.end), 2),
            "text": seg.text.strip(),
        }
        for seg in raw_segments
        if seg.text.strip()
    ]


def _build_heuristic_demo_segments(asset: MediaAsset, language: str) -> list[dict[str, Any]]:
    """Structured timeline sample when local Whisper & Whisper API are not configured yet."""
    dur = max(8.0, float(asset.duration or 14.0))
    step = round(dur / 4.0, 2)
    if language.startswith("en"):
        texts = [
            f"Stop scrolling! Here is why '{asset.title}' works in the first 3 seconds.",
            "Most creators spend 3 hours stitching scripts, captions, and uploads manually.",
            "With a local-first AI studio, you parse, deconstruct, clip, and schedule in one click.",
            "Follow and comment 'ReelFlow' to grab the open-source template today!",
        ]
    else:
        texts = [
            f"先别划走！为什么《{asset.title}》前3秒就能把完播率拉满？",
            "90%的创作者还在手动扒文案、逐帧剪切片、挨个平台传视频，每天白白浪费3小时。",
            "现在用本地AI工作台，从解析字幕、爆款拆解到9:16高光切片和定时发布，一条龙自动搞定。",
            "觉得有用的朋友点赞收藏，评论区扣“工作流”，我把开源部署清单直接发你！",
        ]
    segments: list[dict[str, Any]] = []
    for i, text in enumerate(texts):
        start = round(i * step, 2)
        end = round(min(dur, (i + 1) * step), 2)
        segments.append({"start": start, "end": end, "text": text})
    return segments


async def transcribe_media(
    media_id: str,
    *,
    language: str = "zh",
    model_name: str | None = None,
    ctx: JobContext | None = None,
) -> Transcript:
    """Extract audio via FFmpeg and transcribe into timestamped segments + SRT."""
    async with session_scope() as session:
        asset = await session.get(MediaAsset, media_id)
        if not asset:
            raise ValueError(f"MediaAsset not found: {media_id}")

    mode = str(get_effective_setting("whisper_mode") or "auto").lower()
    chosen_model = model_name or str(get_effective_setting("whisper_model") or "small")
    device = str(get_effective_setting("whisper_device") or "auto")
    whisper_api_key = str(get_effective_setting("whisper_api_key") or "").strip()
    effective_api_key = whisper_api_key or (
        str(get_effective_setting("llm_api_key") or "").strip() if mode == "openai-api" else ""
    )

    audio_path: Path | None = None
    if asset.file_path and Path(asset.file_path).exists():
        if ctx:
            await ctx.update(progress=25, message="Extracting 16kHz audio track via FFmpeg...")
        wav_target = settings.media_dir / f"{asset.id}.wav"
        if await extract_audio(Path(asset.file_path), wav_target):
            audio_path = wav_target
            async with session_scope() as session:
                db_asset = await session.get(MediaAsset, media_id)
                if db_asset:
                    db_asset.audio_path = str(wav_target)

    segments: list[dict[str, Any]] = []
    engine_used = "heuristic-demo"
    model_used = "demo-timeline"

    # 0) If Douyin link & official douyin-open-cli is installed, try official `video text` first
    if asset.platform == "douyin" and asset.source_url and "reelflow-demo" not in asset.source_url:
        from app.engines.douyin_cli import extract_official_video_text, is_douyin_cli_installed

        if is_douyin_cli_installed():
            try:
                if ctx:
                    await ctx.update(progress=40, message="Extracting official transcript via douyin-open-cli video text...")
                cli_res = await extract_official_video_text(asset.source_url)
                if cli_res.get("ok") and cli_res.get("segments"):
                    segments = cli_res["segments"]
                    engine_used = "douyin-open-cli (official video text)"
                    model_used = "douyin-official"
            except Exception as exc:
                if ctx:
                    await ctx.update(log=f"douyin-open-cli video text fallback ({exc})")

    # Try real ASR backends based on configuration
    if not segments and audio_path and mode in ("openai-api", "auto") and effective_api_key:
        try:
            if ctx:
                await ctx.update(progress=55, message="Transcribing via OpenAI-compatible Whisper API...")
            segments, engine_used, model_used = await _transcribe_openai_api(audio_path, language)
        except Exception as exc:
            if ctx:
                await ctx.update(log=f"Whisper API fallback ({exc})")

    if not segments and audio_path and mode in ("faster-whisper", "auto") and has_faster_whisper():
        try:
            if ctx:
                await ctx.update(progress=55, message=f"Running local faster-whisper ({chosen_model})...")
            segments = await asyncio.to_thread(
                _run_faster_whisper_sync, audio_path, chosen_model, device, language
            )
            engine_used = f"faster-whisper ({'cuda' if detect_cuda_available() and device != 'cpu' else 'cpu'})"
            model_used = chosen_model
        except Exception as exc:
            if ctx:
                await ctx.update(log=f"faster-whisper fallback ({exc})")

    if not segments:
        if ctx:
            await ctx.update(
                progress=70,
                message="Using local structured demo timeline (install faster-whisper or set Whisper API key for real ASR)",
            )
        segments = _build_heuristic_demo_segments(asset, language)

    full_text = "\n".join(seg["text"] for seg in segments)
    srt_text = build_srt(segments)

    async with session_scope() as session:
        transcript = Transcript(
            media_id=media_id,
            language=language,
            engine=engine_used,
            model_name=model_used,
            full_text=full_text,
            segments_json=json.dumps(segments, ensure_ascii=False),
            srt_text=srt_text,
        )
        session.add(transcript)
        await session.flush()
        return transcript
