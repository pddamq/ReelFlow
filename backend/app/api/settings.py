"""Runtime settings management & interactive WebUI MCP Hub endpoints."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import (
    PROJECT_ROOT,
    RUNTIME_SETTINGS_KEYS,
    SECRET_SETTINGS_KEYS,
    get_all_effective_settings,
    set_runtime_override,
    settings,
)
from app.database import get_db
from app.mcp.server import invoke_mcp_tool, list_mcp_tools
from app.models import AppSetting, utcnow
from app.schemas import MCPToolInvokeRequest, UpdateSettingsRequest

router = APIRouter(tags=["Settings & MCP"])


LLM_PRESETS = [
    {
        "id": "deepseek",
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
    },
    {
        "id": "qwen",
        "label": "通义千问 (DashScope)",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-plus",
    },
    {
        "id": "openai",
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
    },
    {
        "id": "ollama",
        "label": "Ollama (本地零成本模型)",
        "base_url": "http://127.0.0.1:11434/v1",
        "model": "qwen2.5:7b",
    },
]


@router.get("/settings")
async def get_settings() -> dict:
    return {
        "values": get_all_effective_settings(mask_secrets=True),
        "presets": LLM_PRESETS,
        "data_dir": str(settings.data_path),
    }


@router.put("/settings")
async def update_settings(req: UpdateSettingsRequest, db: AsyncSession = Depends(get_db)) -> dict:
    updated_keys: list[str] = []
    for key, val in req.values.items():
        if key not in RUNTIME_SETTINGS_KEYS:
            continue
        # Preserve existing secret if user submits masked placeholder
        if key in SECRET_SETTINGS_KEYS and isinstance(val, str) and "****" in val:
            continue

        row = await db.get(AppSetting, key)
        serialized = json.dumps(val, ensure_ascii=False)
        if row:
            row.value_json = serialized
            row.updated_at = utcnow()
        else:
            db.add(AppSetting(key=key, value_json=serialized))
        set_runtime_override(key, val)
        updated_keys.append(key)

    await db.commit()
    return {
        "updated": updated_keys,
        "values": get_all_effective_settings(mask_secrets=True),
    }


@router.get("/mcp/info")
async def mcp_hub_info() -> dict:
    backend_dir = (PROJECT_ROOT / "backend").resolve().as_posix()
    python_exec = Path(sys.executable).resolve().as_posix()
    claude_config = {
        "mcpServers": {
            "reelflow": {
                "command": python_exec,
                "args": ["-m", "app.mcp.server"],
                "cwd": backend_dir,
                "env": {
                    "REELFLOW_DATA_DIR": settings.data_path.as_posix(),
                },
            }
        }
    }
    return {
        "protocol": "Model Context Protocol (MCP)",
        "transport": "stdio",
        "tools": list_mcp_tools(),
        "claude_desktop_config": claude_config,
    }


@router.post("/mcp/invoke")
async def mcp_hub_invoke(req: MCPToolInvokeRequest) -> dict:
    try:
        output = await invoke_mcp_tool(req.tool_name, req.arguments)
        return {"ok": True, "tool": req.tool_name, "result": output}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
