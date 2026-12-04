"""FFmpeg & FFprobe subprocess utilities for real local media processing."""

from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path
from typing import Any


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def ffprobe_available() -> bool:
    return shutil.which("ffprobe") is not None


async def _run_cmd(args: list[str], timeout: int = 180) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.communicate()
        return -1, "", f"Command timed out after {timeout}s"

    return (
        proc.returncode or 0,
        stdout_b.decode("utf-8", errors="replace"),
        stderr_b.decode("utf-8", errors="replace"),
    )


async def probe_media(file_path: Path) -> dict[str, Any]:
    """Return duration, width, height, file_size, has_audio via ffprobe."""
    info: dict[str, Any] = {
        "duration": 0.0,
        "width": 0,
        "height": 0,
        "file_size": file_path.stat().st_size if file_path.exists() else 0,
        "has_audio": False,
        "video_codec": "",
    }
    if not file_path.exists() or not ffprobe_available():
        return info

    code, stdout, _ = await _run_cmd(
        [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(file_path),
        ],
        timeout=30,
    )
    if code != 0 or not stdout.strip():
        return info

    try:
        data = json.loads(stdout)
        fmt = data.get("format", {})
        if fmt.get("duration"):
            info["duration"] = round(float(fmt["duration"]), 2)
        for stream in data.get("streams", []):
            ctype = stream.get("codec_type")
            if ctype == "video" and not info["width"]:
                info["width"] = int(stream.get("width") or 0)
                info["height"] = int(stream.get("height") or 0)
                info["video_codec"] = str(stream.get("codec_name") or "")
            elif ctype == "audio":
                info["has_audio"] = True
    except Exception:
        pass
    return info


async def extract_thumbnail(video_path: Path, out_jpg: Path, at_sec: float = 1.0) -> bool:
    """Capture a single representative JPEG frame."""
    if not ffmpeg_available() or not video_path.exists():
        return False
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    code, _, _ = await _run_cmd(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{max(0.0, at_sec):.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(out_jpg),
        ],
        timeout=30,
    )
    if code != 0 and at_sec > 0:
        # Fallback to frame 0 for ultra-short videos
        code, _, _ = await _run_cmd(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-q:v",
                "3",
                str(out_jpg),
            ],
            timeout=30,
        )
    return code == 0 and out_jpg.exists()


async def extract_audio(video_path: Path, out_wav: Path) -> bool:
    """Extract 16kHz mono PCM WAV optimized for Whisper ASR."""
    if not ffmpeg_available() or not video_path.exists():
        return False
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    code, _, _ = await _run_cmd(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "16000",
            "-ac",
            "1",
            str(out_wav),
        ],
        timeout=120,
    )
    return code == 0 and out_wav.exists()


async def clip_video(
    video_path: Path,
    out_mp4: Path,
    start_sec: float,
    end_sec: float,
    vertical: bool = True,
    srt_path: Path | None = None,
) -> tuple[bool, str]:
    """Slice an MP4 clip with optional 9:16 vertical framing and subtitle burn-in."""
    if not ffmpeg_available():
        return False, "FFmpeg is not installed on PATH."
    if not video_path.exists():
        return False, f"Source media not found: {video_path}"

    duration = max(1.0, end_sec - start_sec)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    vf_filters: list[str] = []
    if vertical:
        # Center-crop to 9:16 portrait while preserving aspect ratio
        vf_filters.append("scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280")

    if srt_path and srt_path.exists():
        # Escape Windows drive colons and backslashes for libass subtitles filter
        escaped = srt_path.resolve().as_posix().replace(":", r"\:")
        vf_filters.append(f"subtitles='{escaped}'")

    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{max(0.0, start_sec):.2f}",
        "-i",
        str(video_path),
        "-t",
        f"{duration:.2f}",
    ]
    if vf_filters:
        cmd.extend(["-vf", ",".join(vf_filters)])

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
    )

    code, _, stderr = await _run_cmd(cmd, timeout=240)
    if code == 0 and out_mp4.exists():
        return True, "Clip rendered successfully"

    # If subtitle burn-in failed (e.g., fontconfig missing), retry without subtitles
    if srt_path and vf_filters:
        fallback_cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            f"{max(0.0, start_sec):.2f}",
            "-i",
            str(video_path),
            "-t",
            f"{duration:.2f}",
            *(["-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280"] if vertical else []),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        code2, _, stderr2 = await _run_cmd(fallback_cmd, timeout=240)
        if code2 == 0 and out_mp4.exists():
            return True, "Clip rendered (subtitles skipped due to host libass/font config)"
        return False, stderr2[-400:]

    return False, stderr[-400:]


async def generate_demo_video(out_mp4: Path, duration: int = 14) -> tuple[bool, str]:
    """Generate a real playable MP4 video with audio track via FFmpeg for zero-setup testing."""
    if not ffmpeg_available():
        return False, "FFmpeg is not installed on PATH."

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size=1280x720:rate=25:duration={duration}",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=440:sample_rate=44100:duration={duration}",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    code, _, stderr = await _run_cmd(cmd, timeout=60)
    if code == 0 and out_mp4.exists():
        return True, "Demo video generated"
    return False, stderr[-400:]


async def record_stream_ffmpeg(stream_url: str, out_mp4: Path, duration_seconds: int = 30) -> tuple[bool, str]:
    """Record an HLS/FLV/RTSP livestream URL directly via FFmpeg."""
    if not ffmpeg_available():
        return False, "FFmpeg is not installed on PATH."
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        stream_url,
        "-t",
        str(duration_seconds),
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    code, _, stderr = await _run_cmd(cmd, timeout=duration_seconds + 30)
    if code == 0 and out_mp4.exists() and out_mp4.stat().st_size > 1024:
        return True, "Stream recorded successfully"
    return False, stderr[-400:] or "Stream unreachable"
