<div align="center">

# ReelFlow

### Local-First AI Short-Video Studio & MCP Server

**Parse · Transcribe · Deconstruct Viral Hooks · Auto-Clip Livestreams · Multi-Platform Publish**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![CI](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Vue 3](https://img.shields.io/badge/Vue-3.x-4FC08D?logo=vue.js&logoColor=white)](https://vuejs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![MCP Ready](https://img.shields.io/badge/MCP-Ready-8B5CF6)](./docs/mcp-guide.md)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](./docker-compose.yml)

**English** | [简体中文](./README_CN.md)

</div>

---

## What is ReelFlow?

**ReelFlow** is an open-source, **local-first** AI content creation and multi-platform publishing workbench designed for short-video creators, MCN teams, and AI Agent builders.

Instead of stitching together brittle CLI scripts, ReelFlow unifies permissive open-source ecosystems (**Apache-2.0 / MIT only**) behind a **sleek Vue 3 Studio**, a **zero-config SQLite + FastAPI backend**, and a **native Model Context Protocol (MCP) Server** so both humans and AI agents (Claude Desktop, Cursor, Dify, n8n) can operate the full short-video pipeline locally.

```mermaid
flowchart LR
    A["Input\nDouyin / TikTok / Bilibili URL\nLocal Video / Live Stream"] --> B["Media Engine\nParser Adapter + FFmpeg"]
    B --> C["AI Studio\nfaster-whisper + OpenAI-Compatible LLM"]
    C --> D["Viral Script & Auto-Clip\nHook Analysis · Rewrites · SRT · MP4 Highlights"]
    D --> E["Multi-Platform Publisher\nOfficial Douyin OpenAPI + Local Playwright"]
    M["MCP Server\nClaude · Cursor · Dify · n8n"] -.-> B
    M -.-> C
    M -.-> E
```

---

## Key Features

- **Local-First & Zero Server Cost**: Runs completely on your own PC, workstation, or home NAS. Uses your local IP, local GPU/CPU, and SQLite — cookies and secrets never leave your machine.
- **Multi-Source Video Ingestion**: Paste Douyin / TikTok / Bilibili links (via pluggable Apache-2.0 parser adapter or sidecar), drag-and-drop local videos, or generate an instant demo sample with FFmpeg to test immediately.
- **Speech-to-Text & Subtitle Studio**: Powered by `faster-whisper` (auto CUDA/CPU detection) or OpenAI-compatible Whisper API, with SRT/VTT export and live subtitle timeline editing.
- **AI Viral Deconstruction & Script Rewriting**: Connect DeepSeek, Qwen, OpenAI, or local Ollama to break down the *Golden First 3 Seconds*, retention pacing, viral score, and generate multi-style rewrite scripts & hashtags.
- **Livestream Monitoring & AI Highlight Clipping**: Monitor livestreams, record with FFmpeg, detect danmaku/energy peaks, and slice vertical `9:16` highlight MP4 clips with burned-in captions.
- **Dual-Mode Multi-Platform Publishing**:
  - **Official Compliant Channel**: Built-in Douyin Open Platform OAuth 2.0 + OpenAPI v2 adapter (enterprise / Blue-V compliant).
  - **Local Automation Channel**: Web-based QR login flow, cookie health checks, and scheduled publishing across Douyin, Xiaohongshu, Bilibili, Kuaishou, WeChat Channels, and TikTok.
- **Native MCP Server (8 Tools)**: Control the entire studio from Claude Desktop, Cursor, or any MCP client using natural language.
- **Clean Permissive Licensing**: 100% **Apache-2.0** repository integrating only Apache-2.0 / MIT compatible ecosystems.

---

## Quick Start (Under 2 Minutes)

### Option 1: One-Click Local Run (Windows / macOS / Linux)

Make sure **Python 3.10+**, **Node.js 20+**, and **FFmpeg** are installed, then:

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow

# Windows
start.bat

# macOS / Linux
chmod +x start.sh && ./start.sh
```

Open **http://127.0.0.1:8000** in your browser.

### Option 2: Docker Compose

```bash
cp .env.example .env

# Core ReelFlow Studio (WebUI + API + MCP)
docker compose up -d

# Full stack with optional Douyin_TikTok_Download_API sidecar (Apache-2.0)
docker compose --profile full up -d
```

### Optional AI & Automation Extras

```bash
# Install optional local faster-whisper, Playwright & f2 parser adapters
pip install -r backend/requirements-ai.txt
playwright install chromium
```

---

## Connect to Claude Desktop / Cursor via MCP

Add ReelFlow to your MCP client configuration (see [docs/mcp-guide.md](./docs/mcp-guide.md) for full instructions):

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

Then ask your AI assistant:
> *"Parse this Douyin video, extract the transcript, deconstruct its viral hook, rewrite a tech-focused script, and schedule it for tomorrow at 8 PM."*

### Built-in MCP Tools

| Tool Name | Description |
| :--- | :--- |
| `reelflow_system_status` | Inspect local FFmpeg, Whisper, LLM, Playwright, and Douyin OpenAPI readiness |
| `reelflow_parse_video` | Ingest a video URL (Douyin/TikTok/Bilibili) or create a local asset |
| `reelflow_list_media` | Query the local media asset library with metadata |
| `reelflow_transcribe_media` | Extract audio via FFmpeg and generate timestamped transcript + SRT |
| `reelflow_analyze_viral` | Run AI viral deconstruction (3s hook, pacing, score, multi-style rewrites) |
| `reelflow_clip_highlight` | Slice a highlight MP4 segment (optionally `9:16` vertical) via FFmpeg |
| `reelflow_schedule_publish` | Create a scheduled multi-platform publishing task |
| `reelflow_douyin_oauth_url` | Generate an official Douyin Open Platform OAuth 2.0 authorization URL |

---

## Architecture & Ecosystem Credits

ReelFlow stands on the shoulders of permissive open-source projects (all **Apache-2.0** or **MIT**):

- [Evil0ctal/Douyin_TikTok_Download_API](https://github.com/Evil0ctal/Douyin_TikTok_Download_API) (Apache-2.0) — Optional HTTP parser sidecar
- [Johnserf-Seed/f2](https://github.com/Johnserf-Seed/f2) (Apache-2.0) — Optional Python media downloader adapter
- [ihmily/DouyinLiveRecorder](https://github.com/ihmily/DouyinLiveRecorder) (MIT) — Livestream monitoring ecosystem compatibility
- [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT) — Fast local Whisper transcription
- [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) (MIT) — Multi-platform Playwright upload workflow inspiration
- [harry0703/MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) (MIT) — AI video synthesis workflow reference

See [THIRD_PARTY_LICENSES.md](./THIRD_PARTY_LICENSES.md) and [docs/architecture.md](./docs/architecture.md) for full details.

---

## Disclaimer

ReelFlow is provided for **educational, personal productivity, and authorized content management** purposes. Users are solely responsible for complying with applicable laws, copyright regulations, and the Terms of Service of any third-party platform (Douyin, TikTok, Xiaohongshu, Bilibili, etc.). For commercial or enterprise automation on Douyin, please enable and use the built-in **Official Douyin Open Platform API** mode.

## License

Licensed under the [Apache License 2.0](./LICENSE).
