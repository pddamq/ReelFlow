"""Configuration management for ReelFlow.

Supports `.env` defaults plus runtime overrides stored in SQLite (`app_settings`),
allowing users to edit API keys and adapter URLs directly in the WebUI without restart.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server
    reelflow_host: str = "127.0.0.1"
    reelflow_port: int = 8000
    reelflow_data_dir: str = str(PROJECT_ROOT / "data")
    reelflow_log_level: str = "INFO"

    # LLM (OpenAI-compatible)
    llm_provider: str = "deepseek"
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"

    # Whisper Speech-to-Text
    whisper_mode: str = "auto"  # auto | faster-whisper | openai-api | mock
    whisper_model: str = "small"
    whisper_device: str = "auto"  # auto | cuda | cpu
    whisper_api_base_url: str = ""
    whisper_api_key: str = ""

    # Video Parser Adapter (e.g., Evil0ctal/Douyin_TikTok_Download_API)
    parser_api_url: str = ""
    parser_timeout: int = 30

    # Official Douyin Open CLI (Personal Account Channel, launched Dec 2026)
    douyin_cli_path: str = ""
    douyin_cli_config_dir: str = ""
    douyin_cli_safe_mode: bool = True

    # Official Douyin Open Platform API (Compliant Mode)
    douyin_client_key: str = ""
    douyin_client_secret: str = ""
    douyin_redirect_uri: str = "http://127.0.0.1:8000/api/v1/publish/douyin/oauth/callback"

    # Multi-Platform Local Publisher
    publisher_headless: bool = True
    publisher_scan_interval_seconds: int = 30

    # Security
    reelflow_secret_key: str = "change-me-in-production"

    @property
    def data_path(self) -> Path:
        raw = os.environ.get("REELFLOW_DATA_DIR", self.reelflow_data_dir)
        p = Path(raw)
        if not p.is_absolute():
            p = (PROJECT_ROOT / p).resolve()
        return p

    @property
    def media_dir(self) -> Path:
        return self.data_path / "media"

    @property
    def clips_dir(self) -> Path:
        return self.data_path / "clips"

    @property
    def live_dir(self) -> Path:
        return self.data_path / "live"

    @property
    def sessions_dir(self) -> Path:
        return self.data_path / "sessions"

    @property
    def thumbs_dir(self) -> Path:
        return self.data_path / "thumbs"

    @property
    def db_path(self) -> Path:
        return self.data_path / "reelflow.db"

    @property
    def frontend_dist_dir(self) -> Path:
        return PROJECT_ROOT / "frontend" / "dist"

    def ensure_dirs(self) -> None:
        for d in (
            self.data_path,
            self.media_dir,
            self.clips_dir,
            self.live_dir,
            self.sessions_dir,
            self.thumbs_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()

# Runtime override cache synced with SQLite `app_settings`
RUNTIME_SETTINGS_KEYS = {
    "llm_provider",
    "llm_base_url",
    "llm_api_key",
    "llm_model",
    "whisper_mode",
    "whisper_model",
    "whisper_device",
    "whisper_api_base_url",
    "whisper_api_key",
    "parser_api_url",
    "parser_timeout",
    "douyin_cli_path",
    "douyin_cli_config_dir",
    "douyin_cli_safe_mode",
    "douyin_client_key",
    "douyin_client_secret",
    "douyin_redirect_uri",
    "publisher_headless",
}

SECRET_SETTINGS_KEYS = {
    "llm_api_key",
    "whisper_api_key",
    "douyin_client_secret",
}

_runtime_overrides: dict[str, Any] = {}


def set_runtime_override(key: str, value: Any) -> None:
    if key in RUNTIME_SETTINGS_KEYS:
        _runtime_overrides[key] = value


def clear_runtime_overrides() -> None:
    _runtime_overrides.clear()


def get_effective_setting(key: str) -> Any:
    if key in _runtime_overrides and _runtime_overrides[key] is not None:
        return _runtime_overrides[key]
    return getattr(settings, key, None)


def get_all_effective_settings(mask_secrets: bool = True) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key in sorted(RUNTIME_SETTINGS_KEYS):
        val = get_effective_setting(key)
        if mask_secrets and key in SECRET_SETTINGS_KEYS and isinstance(val, str) and val:
            if len(val) > 8:
                result[key] = f"{val[:4]}****{val[-4:]}"
            else:
                result[key] = "****"
            result[f"{key}_configured"] = True
        else:
            result[key] = val
            if key in SECRET_SETTINGS_KEYS:
                result[f"{key}_configured"] = bool(val)
    return result
