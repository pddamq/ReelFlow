# ReelFlow System Architecture

## 1. Design Philosophy

ReelFlow is architected around four principles:

1. **Local-First Persistence**: All state lives in a single SQLite database (`data/reelflow.db`) and local media directories (`data/media`, `data/clips`, `data/live`, `data/sessions`). No mandatory external DB or cloud relay.
2. **Graceful Degradation & Adapter Pattern**: Every heavy or external capability (video parser, Whisper ASR, LLM provider, Playwright publisher, Douyin OpenAPI) is encapsulated behind a clean Python adapter. If an optional library or key is absent, the core studio remains fully operational with clear readiness telemetry.
3. **Dual Interface (Human + AI Agent)**: Both the Vue 3 WebUI (over REST + WebSocket) and AI Clients (over MCP `stdio` / HTTP bridge) call the exact same service engines, ensuring feature parity.
4. **Permissive License Isolation**: Core code is Apache-2.0; external CLI tools (`ffmpeg`/`ffprobe`) are called via subprocesses, and third-party open-source ecosystems are accessed via HTTP APIs or optional MIT/Apache-2.0 Python adapters.

## 2. Backend Module Layout

```text
backend/app/
├── main.py                # FastAPI ASGI app, SPA static serving, WebSocket /ws/events
├── config.py              # Environment + SQLite runtime configuration resolver
├── database.py            # Async SQLAlchemy 2.0 engine (aiosqlite)
├── models.py              # 9 normalized ORM tables
├── core/
│   ├── events.py          # Pub/Sub event hub pushing live task updates to WebSockets
│   ├── task_runner.py     # Async background job tracker + scheduled publish daemon
│   └── media_utils.py     # FFmpeg/FFprobe wrappers (probe, thumbnail, audio, clip, vertical crop)
├── engines/
│   ├── parser_engine.py   # Multi-strategy parser (External API -> f2 -> builtin httpx -> local)
│   ├── transcribe_engine.py # faster-whisper -> OpenAI Whisper API -> deterministic fallback
│   ├── ai_engine.py       # OpenAI-compatible LLM viral deconstruction & script rewriting
│   ├── live_engine.py     # FFmpeg stream recorder + danmaku peak highlighter + clip slicer
│   ├── publish_engine.py  # Dual-mode publisher (Douyin OpenAPI + Local Playwright/QR flow)
│   └── douyin_openapi.py  # Official Douyin Open Platform v2 client (OAuth2, upload, publish, comments)
├── api/                   # REST endpoints mounted under /api/v1/*
└── mcp/
    └── server.py          # Model Context Protocol server exposing 8 tools + 2 resources
```

## 3. Data Model Overview

- `media_assets`: Imported or parsed videos, metadata (duration, resolution, author, engagement stats), local file & thumbnail paths.
- `transcripts`: Speech-to-text full text, JSON segments with timestamps, SRT export text, engine/model provenance.
- `ai_analyses`: Structured viral breakdown (hook score, pacing score, retention tips, golden 3s breakdown, multi-style rewrite scripts, hashtags).
- `live_rooms`: Monitored livestream rooms, platform, status, recording PID/path, recorded danmaku timeline JSON.
- `highlight_clips`: Auto-detected or manual highlight time ranges, output MP4 path, vertical flag, caption burn-in status.
- `account_sessions`: Multi-platform account connections (`oauth_openapi` or `local_browser`), encrypted/masked cookies, OAuth tokens, health status.
- `publish_tasks`: Scheduled or immediate publish jobs tied to an asset/clip and target account, with platform post URL & error trace.
- `pipeline_jobs`: Unified real-time job ledger powering the WebUI task drawer and WebSocket progress stream.
- `app_settings`: Runtime-editable key-value settings overriding `.env` defaults without restarting the server.
