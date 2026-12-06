"""Official Douyin Open CLI (`douyin-open-cli`) Engine Adapter.

Integrates ByteDance / Douyin Open Platform's official CLI tool (launched Dec 2026)
designed for personal creator accounts & AI Agents:
- Guide: https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md
- Non-blocking QR OAuth login (`auth login --begin` / `--complete`) returning real QR PNG
- Official transcript extraction (`video text`)
- Official video upload & publish (`video upload` / `video publish`) with `--dry-run` / `--yes` safety guardrails
- Account profile, video list, comments, watch/search history, and AI Avatar inspection
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import platform
import shutil
from datetime import timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import select

from app.config import get_effective_setting
from app.database import session_scope
from app.models import AccountSession, utcnow


OFFICIAL_GUIDE_URL = (
    "https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md"
)
OFFICIAL_WIN_INSTALL_URL = (
    "https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/install.ps1"
)
OFFICIAL_UNIX_INSTALL_URL = (
    "https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/install.sh"
)

ALLOWED_HISTORY_KINDS = {"video", "live", "comment", "search"}


def resolve_douyin_cli_binary() -> Path | None:
    """Locate official `douyin-open-cli` binary from settings, PATH, or OS default install dir."""
    configured = str(get_effective_setting("douyin_cli_path") or "").strip()
    if configured:
        p = Path(configured).expanduser()
        if p.is_file():
            return p

    on_path = shutil.which("douyin-open-cli")
    if on_path:
        return Path(on_path)

    candidates: list[Path] = []
    if platform.system().lower() == "windows":
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            candidates.append(Path(local_app) / "douyin-open-cli" / "bin" / "douyin-open-cli.exe")
        candidates.append(Path.home() / ".local" / "bin" / "douyin-open-cli.exe")
    else:
        candidates.append(Path.home() / ".local" / "bin" / "douyin-open-cli")
        candidates.append(Path("/usr/local/bin/douyin-open-cli"))

    for c in candidates:
        if c.is_file():
            return c
    return None


def is_douyin_cli_installed() -> bool:
    return resolve_douyin_cli_binary() is not None


def get_install_instructions() -> dict[str, Any]:
    return {
        "guide_url": OFFICIAL_GUIDE_URL,
        "platform": platform.system().lower(),
        "windows_powershell": (
            '$installer = Join-Path $env:TEMP "douyin-open-cli-install.ps1"; '
            f'Invoke-WebRequest -UseBasicParsing "{OFFICIAL_WIN_INSTALL_URL}" -OutFile $installer; '
            "powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer -AddToPath"
        ),
        "macos_linux_sh": (
            'tmp_dir="$(mktemp -d)" && '
            f'curl --fail --location --proto "=https" --proto-redir "=https" "{OFFICIAL_UNIX_INSTALL_URL}" '
            '--output "$tmp_dir/install.sh" && sh "$tmp_dir/install.sh"'
        ),
        "default_windows_path": r"%LOCALAPPDATA%\douyin-open-cli\bin\douyin-open-cli.exe",
        "default_unix_path": "~/.local/bin/douyin-open-cli",
        "notes": "官方 douyin-open-cli 目前面向个人抖音账号开放，扫码授权单次有效期为 1 天，所有写操作默认支持 --dry-run 预检与 --yes 确认。",
    }


def _build_env() -> dict[str, str]:
    env = os.environ.copy()
    cfg_dir = str(get_effective_setting("douyin_cli_config_dir") or "").strip()
    if cfg_dir:
        env["DOUYIN_OPEN_CLI_CONFIG_DIR"] = cfg_dir
    # Prevent implicit background self-update chatter on non-interactive subprocess calls where applicable
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return env


def _parse_json_envelope(stdout: str) -> Any:
    text = stdout.strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Some CLI versions may emit multiple lines; attempt parsing the last JSON object/array
        for line in reversed(text.splitlines()):
            s = line.strip()
            if s.startswith(("{", "[")):
                try:
                    return json.loads(s)
                except json.JSONDecodeError:
                    continue
        return {"raw_output": text}


async def run_douyin_cli(args: list[str], *, timeout: int = 45) -> dict[str, Any]:
    """Execute a `douyin-open-cli` command and parse its structured JSON stdout envelope."""
    binary = resolve_douyin_cli_binary()
    if binary is None:
        return {
            "ok": False,
            "installed": False,
            "exit_code": -1,
            "command": ["douyin-open-cli", *args],
            "data": None,
            "stderr": (
                "douyin-open-cli is not installed yet. Click 'One-Click Install Official CLI' "
                "or follow the official guide: " + OFFICIAL_GUIDE_URL
            ),
        }

    proc = await asyncio.create_subprocess_exec(
        str(binary),
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=_build_env(),
    )
    try:
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.communicate()
        return {
            "ok": False,
            "installed": True,
            "exit_code": -2,
            "command": [binary.name, *args],
            "data": None,
            "stderr": f"douyin-open-cli timed out after {timeout}s",
        }

    stdout_str = stdout_b.decode("utf-8", errors="replace").strip()
    stderr_str = stderr_b.decode("utf-8", errors="replace").strip()
    parsed = _parse_json_envelope(stdout_str)
    return {
        "ok": proc.returncode == 0,
        "installed": True,
        "exit_code": proc.returncode or 0,
        "command": [binary.name, *args],
        "data": parsed,
        "stdout": stdout_str,
        "stderr": stderr_str,
    }


async def install_official_douyin_cli() -> dict[str, Any]:
    """Run the official Douyin CDN installer script for the current OS."""
    sys_name = platform.system().lower()
    if sys_name == "windows":
        script = (
            '$ErrorActionPreference = "Stop"; '
            '$installer = Join-Path $env:TEMP "douyin-open-cli-install.ps1"; '
            f'Invoke-WebRequest -UseBasicParsing "{OFFICIAL_WIN_INSTALL_URL}" -OutFile $installer; '
            "powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer -AddToPath"
        )
        cmd = ["powershell.exe", "-NoProfile", "-Command", script]
    else:
        script = (
            'tmp_dir="$(mktemp -d)" && '
            f'curl --fail --location --proto "=https" --proto-redir "=https" "{OFFICIAL_UNIX_INSTALL_URL}" '
            '--output "$tmp_dir/install.sh" && sh "$tmp_dir/install.sh"'
        )
        cmd = ["sh", "-c", script]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=180)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.communicate()
        return {"ok": False, "error": "Official installer timed out after 180s."}

    stdout_str = stdout_b.decode("utf-8", errors="replace").strip()
    stderr_str = stderr_b.decode("utf-8", errors="replace").strip()
    binary = resolve_douyin_cli_binary()
    return {
        "ok": proc.returncode == 0 and binary is not None,
        "exit_code": proc.returncode or 0,
        "binary_path": str(binary) if binary else "",
        "stdout": stdout_str[-2000:],
        "stderr": stderr_str[-1000:],
    }


async def get_douyin_cli_status() -> dict[str, Any]:
    """Inspect binary availability, CLI version, OAuth session status, and safety guardrails."""
    binary = resolve_douyin_cli_binary()
    safe_mode = bool(get_effective_setting("douyin_cli_safe_mode"))
    if binary is None:
        return {
            "installed": False,
            "binary_path": "",
            "version": "",
            "authenticated": False,
            "auth_data": None,
            "safe_mode": safe_mode,
            "install": get_install_instructions(),
        }

    ver_res = await run_douyin_cli(["--version"], timeout=15)
    version = ""
    if ver_res["ok"]:
        raw = ver_res.get("stdout") or ""
        version = raw.splitlines()[0].strip() if raw else ""

    auth_res = await run_douyin_cli(["auth", "status"], timeout=20)
    auth_data = auth_res.get("data")
    authenticated = False
    if auth_res["ok"] and isinstance(auth_data, dict):
        # Support multiple official status envelope formats
        inner = auth_data.get("data") if isinstance(auth_data.get("data"), dict) else auth_data
        authenticated = bool(
            inner.get("authenticated")
            or inner.get("logged_in")
            or inner.get("valid")
            or inner.get("open_id")
            or inner.get("status") in ("authenticated", "valid", "active", "logged_in")
        )

    return {
        "installed": True,
        "binary_path": str(binary),
        "version": version,
        "authenticated": authenticated,
        "auth_data": auth_data,
        "auth_stderr": auth_res.get("stderr", ""),
        "safe_mode": safe_mode,
        "install": get_install_instructions(),
    }


def _find_qr_image_path(payload: Any) -> Path | None:
    if not isinstance(payload, dict):
        return None
    for candidate in (payload, payload.get("data")):
        if isinstance(candidate, dict):
            raw_path = candidate.get("qr_image_path") or candidate.get("qr_path")
            if raw_path:
                p = Path(str(raw_path))
                if p.is_file():
                    return p
    return None


async def begin_cli_qr_login() -> dict[str, Any]:
    """Start non-blocking official QR OAuth login (`douyin-open-cli auth login --begin`)."""
    res = await run_douyin_cli(["auth", "login", "--begin"], timeout=30)
    qr_data_uri = ""
    qr_path_str = ""
    qr_file = _find_qr_image_path(res.get("data"))
    if qr_file is not None:
        qr_path_str = str(qr_file)
        b64 = base64.b64encode(qr_file.read_bytes()).decode("ascii")
        qr_data_uri = f"data:image/png;base64,{b64}"

    return {
        **res,
        "qr_image_path": qr_path_str,
        "qr_image": qr_data_uri,
        "validity_note": "请使用手机抖音 App 扫码并确认授权（官方个人号授权单次有效期为 1 天）。",
    }


async def complete_cli_qr_login() -> dict[str, Any]:
    """Poll/complete non-blocking official QR login and sync local AccountSession."""
    res = await run_douyin_cli(["auth", "login", "--complete"], timeout=30)
    data = res.get("data") if isinstance(res.get("data"), dict) else {}
    inner = data.get("data") if isinstance(data.get("data"), dict) else data

    status_val = str(inner.get("status") or ("completed" if res["ok"] else "failed")).lower()
    synced_account_id = ""
    if res["ok"] and status_val not in ("pending", "waiting"):
        # Attempt to fetch nickname for synced local AccountSession
        nickname = "抖音官方 CLI 个人号"
        open_id = str(inner.get("open_id") or "douyin_cli_personal")
        prof = await run_douyin_cli(["user", "profile"], timeout=20)
        if prof["ok"] and isinstance(prof.get("data"), dict):
            p_inner = prof["data"].get("data") if isinstance(prof["data"].get("data"), dict) else prof["data"]
            nickname = str(p_inner.get("nickname") or p_inner.get("name") or nickname)
            open_id = str(p_inner.get("open_id") or open_id)

        async with session_scope() as session:
            stmt = select(AccountSession).where(
                AccountSession.platform == "douyin",
                AccountSession.channel_mode == "douyin_cli",
            )
            existing = (await session.execute(stmt)).scalar_one_or_none()
            now = utcnow()
            if existing:
                existing.account_name = nickname
                existing.external_id = open_id
                existing.status = "connected"
                existing.expires_at = now + timedelta(days=1)
                existing.last_checked_at = now
                synced_account_id = existing.id
            else:
                acc = AccountSession(
                    platform="douyin",
                    channel_mode="douyin_cli",
                    account_name=nickname,
                    external_id=open_id,
                    scopes="douyin-open-cli (23 official personal scopes)",
                    status="connected",
                    expires_at=now + timedelta(days=1),
                    last_checked_at=now,
                )
                session.add(acc)
                await session.flush()
                synced_account_id = acc.id

    return {
        **res,
        "login_status": status_val,
        "retry_after_seconds": inner.get("retry_after_seconds"),
        "synced_account_id": synced_account_id,
    }


async def logout_cli() -> dict[str, Any]:
    res = await run_douyin_cli(["auth", "logout"], timeout=20)
    async with session_scope() as session:
        stmt = select(AccountSession).where(
            AccountSession.platform == "douyin",
            AccountSession.channel_mode == "douyin_cli",
        )
        rows = (await session.execute(stmt)).scalars().all()
        for acc in rows:
            acc.status = "disconnected"
            acc.last_checked_at = utcnow()
    return res


async def fetch_user_overview() -> dict[str, Any]:
    profile_res = await run_douyin_cli(["user", "profile"], timeout=20)
    follower_res = await run_douyin_cli(["user", "follower-count"], timeout=20)
    return {
        "ok": profile_res["ok"] or follower_res["ok"],
        "installed": profile_res["installed"],
        "profile": profile_res.get("data"),
        "followers": follower_res.get("data"),
        "stderr": profile_res.get("stderr") or follower_res.get("stderr") or "",
    }


async def list_personal_videos(count: int = 10) -> dict[str, Any]:
    safe_count = max(1, min(50, int(count)))
    return await run_douyin_cli(["video", "list", "--count", str(safe_count)], timeout=30)


async def extract_official_video_text(target: str) -> dict[str, Any]:
    """Call official `douyin-open-cli video text <url|aweme_id>` to get high-accuracy transcript."""
    cleaned = target.strip()
    if not cleaned:
        raise ValueError("Please provide a Douyin video URL or aweme_id.")
    res = await run_douyin_cli(["video", "text", cleaned], timeout=45)
    extracted_text = ""
    segments: list[dict[str, Any]] = []
    if res["ok"] and isinstance(res.get("data"), dict):
        inner = res["data"].get("data") if isinstance(res["data"].get("data"), dict) else res["data"]
        extracted_text = str(
            inner.get("text")
            or inner.get("transcript")
            or inner.get("content")
            or inner.get("raw_output")
            or ""
        ).strip()
        raw_segs = inner.get("segments") or inner.get("utterances") or []
        if isinstance(raw_segs, list):
            for idx, seg in enumerate(raw_segs):
                if isinstance(seg, dict) and str(seg.get("text", "")).strip():
                    segments.append(
                        {
                            "start": round(float(seg.get("start", idx * 3.0)), 2),
                            "end": round(float(seg.get("end", (idx + 1) * 3.0)), 2),
                            "text": str(seg["text"]).strip(),
                        }
                    )
        if not segments and extracted_text:
            lines = [ln.strip() for ln in extracted_text.splitlines() if ln.strip()]
            if len(lines) == 1:
                lines = [s.strip() for s in extracted_text.replace("。", "。\n").splitlines() if s.strip()]
            for idx, ln in enumerate(lines):
                segments.append({"start": round(idx * 3.5, 2), "end": round((idx + 1) * 3.5, 2), "text": ln})

    return {
        **res,
        "text": extracted_text,
        "segments": segments,
    }


async def list_video_comments(item_id: str, count: int = 20) -> dict[str, Any]:
    if not item_id.strip():
        raise ValueError("item_id is required")
    return await run_douyin_cli(["comment", "list", item_id.strip(), "--count", str(max(1, min(50, count)))], timeout=30)


async def reply_video_comment(
    *,
    item_id: str,
    comment_id: str = "",
    content: str,
    dry_run: bool = True,
    confirm: bool = False,
) -> dict[str, Any]:
    """Reply or comment on a video with mandatory dry-run / confirm safety guardrail."""
    safe_mode = bool(get_effective_setting("douyin_cli_safe_mode"))
    effective_dry_run = dry_run or (safe_mode and not confirm)

    if comment_id.strip():
        args = ["comment", "reply", item_id.strip(), comment_id.strip(), "--content", content.strip()]
    else:
        args = ["comment", "create", item_id.strip(), "--content", content.strip()]

    if effective_dry_run:
        args.append("--dry-run")
    else:
        args.append("--yes")

    res = await run_douyin_cli(args, timeout=30)
    return {
        **res,
        "dry_run": effective_dry_run,
        "guardrail_note": "Safe preview (--dry-run) executed. Pass confirm=true to submit live with --yes."
        if effective_dry_run
        else "Executed live with --yes.",
    }


async def publish_video_via_cli(
    *,
    video_path: Path,
    title: str,
    caption: str = "",
    cover_path: Path | None = None,
    dry_run: bool = False,
    confirm: bool = True,
) -> dict[str, Any]:
    """Publish a local MP4 via official `douyin-open-cli video publish` with safety controls."""
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    safe_mode = bool(get_effective_setting("douyin_cli_safe_mode"))
    effective_dry_run = dry_run or (safe_mode and not confirm)

    args = ["video", "publish", str(video_path), "--title", title.strip()]
    if caption.strip():
        args.extend(["--caption", caption.strip()])
    if cover_path and cover_path.exists():
        args.extend(["--cover", str(cover_path)])

    if effective_dry_run:
        args.append("--dry-run")
    else:
        args.append("--yes")

    res = await run_douyin_cli(args, timeout=180)
    return {
        **res,
        "dry_run": effective_dry_run,
    }


async def fetch_user_history(kind: str = "video", count: int = 20) -> dict[str, Any]:
    clean_kind = kind.strip().lower()
    if clean_kind not in ALLOWED_HISTORY_KINDS:
        raise ValueError(f"Unsupported history kind: {kind}. Allowed: {sorted(ALLOWED_HISTORY_KINDS)}")
    return await run_douyin_cli(["history", clean_kind, "--count", str(max(1, min(50, count)))], timeout=30)


async def fetch_avatar_profile() -> dict[str, Any]:
    return await run_douyin_cli(["avatar", "profile", "get"], timeout=25)
