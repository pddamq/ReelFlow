# ReelFlow MCP (Model Context Protocol) Integration Guide

ReelFlow ships with a built-in **MCP Server** (`app.mcp.server`) so AI assistants such as **Claude Desktop**, **Cursor**, **Windsurf**, **Dify**, or **n8n** can directly orchestrate your local short-video workflow.

## 1. Prerequisites

Ensure the ReelFlow backend virtual environment is installed:

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Claude Desktop Configuration

Edit `claude_desktop_config.json`:

- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "reelflow": {
      "command": "C:/path/to/reelflow/backend/.venv/Scripts/python.exe",
      "args": ["-m", "app.mcp.server"],
      "cwd": "C:/path/to/reelflow/backend",
      "env": {
        "REELFLOW_DATA_DIR": "C:/path/to/reelflow/data"
      }
    }
  }
}
```

## 3. Cursor Configuration

Open **Cursor Settings → MCP → Add New MCP Server** (or `.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "reelflow": {
      "command": "python",
      "args": ["-m", "app.mcp.server"],
      "cwd": "/absolute/path/to/reelflow/backend"
    }
  }
}
```

## 4. Available MCP Tools

1. `reelflow_system_status` — Inspect local FFmpeg, Whisper, LLM, Playwright, and Douyin OpenAPI status.
2. `reelflow_parse_video(url, download=True)` — Parse a Douyin/TikTok/Bilibili link into the local media library.
3. `reelflow_list_media(limit=20)` — List local media assets with IDs, durations, and statuses.
4. `reelflow_transcribe_media(media_id, language="zh")` — Extract audio with FFmpeg and transcribe with timestamps.
5. `reelflow_analyze_viral(media_id, target_niche="科技AI", tone="干货犀利")` — Deconstruct viral structure and generate 3 rewritten scripts.
6. `reelflow_clip_highlight(media_id, start_sec, end_sec, vertical=True, title="")` — Slice a real MP4 highlight clip using FFmpeg.
7. `reelflow_schedule_publish(media_id, platform, title, tags, scheduled_at="")` — Queue a multi-platform publishing task.
8. `reelflow_douyin_oauth_url(scopes="user_info,video.create.bind,video.data.bind")` — Generate an official Douyin Open Platform OAuth 2.0 authorization URL.

## 5. Interactive Testing in WebUI

You can also inspect schemas and invoke any MCP tool directly from the browser at **http://127.0.0.1:8000/mcp**.
