<div align="center">

# ReelFlow

### Official Douyin Open CLI (`douyin-open-cli`) GUI Studio, Local AI Short-Video Factory & MCP Server

> **抖音官方 CLI (`douyin-open-cli`) 可视化图形工作台 & 本地 AI 短视频工厂** — 支持抖音个人号零风控扫码发布、官方免下载秒提逐字稿、AI 爆款脚本拆解、直播高光 9:16 切片、六大平台分发（抖音 / 小红书 / B站 / 快手 / 视频号 / TikTok）与 11 个 Claude/Cursor MCP 工具。

**🔥 Native Dec 2026 Official `douyin-open-cli` Integration: Zero-Risk Personal Account QR Auth · Official Instant Video Transcripts · `--dry-run` Write Safety Guardrails · AI Viral Script Lab · `9:16` Live Auto-Clipping · 6-Platform Publishing**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![CI](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml)
[![Douyin CLI](https://img.shields.io/badge/Douyin_Official_CLI-Native_Support-10B981?logo=tiktok&logoColor=white)](#spotlight-native-official-douyin-open-cli-integration)
[![MCP Server](https://img.shields.io/badge/MCP_Server-11_Tools-8B5CF6)](./docs/mcp-guide.md)
[![Stack](https://img.shields.io/badge/Vue_3_+_FastAPI-Local--First-0ea5e9)](#quick-start-2-minutes)

**English** | [简体中文](./README_CN.md)

</div>

---

## What Does ReelFlow Do?

In one sentence: **ReelFlow turns ByteDance's newly launched official `douyin-open-cli` into a full-featured, local-first AI short-video factory and multi-platform publishing studio.**

In December 2026, Douyin Open Platform released **`douyin-open-cli`**, officially opening compliant CLI access for **personal creator accounts** and AI Agents. However, raw CLI usage still requires terminal commands, lacks visual safety review, and does not handle video editing, AI viral breakdown, or cross-platform publishing.

**ReelFlow wraps the official `douyin-open-cli` inside a modern dark Vue 3 studio + FFmpeg/LLM pipeline + 11-tool MCP Server:**
- **No Terminal Friction**: One-click official CLI installer, in-browser QR OAuth login (`--begin` / `--complete`), one-click official `video text` transcript extraction, comment management, watch/search history, and AI Avatar inspection.
- **Full Content Creation Loop**: Official transcript → DeepSeek / Qwen / OpenAI / local Ollama **Golden 3s Viral Deconstruction + 3 Rewritten Scripts** → FFmpeg **`9:16` vertical highlight clipping** → **Triple-Channel Publishing** across 6 major platforms.
- **100% Local-First & Zero Server Bills**: Videos, SQLite DB, credentials, and keys never leave your own PC or home NAS.

---

## Spotlight: Native Official `douyin-open-cli` Integration

| Capability | Raw `douyin-open-cli` | **ReelFlow v0.2 + `douyin-open-cli`** |
| :--- | :--- | :--- |
| **Install & QR Login** | Manual shell scripts & opening local PNG paths | **One-click WebUI installer + live QR modal + polling confirmation** synced directly to your publish accounts |
| **Transcripts (`video text`)** | Raw JSON output in terminal | **Instant official transcript → 1-click import to AI Viral Lab** (5-axis score, Golden 3s, 3 scripts, SRT export) |
| **Write Safety Guardrails** | Easy for an LLM to misfire `--yes` | **Built-in Safe Mode**: defaults write actions (publish/comment) to `--dry-run` preview until explicitly confirmed |
| **Editing & Live Clipping** | Not included | **Built-in FFmpeg studio**: livestream capture, danmaku peak detection, `9:16` vertical MP4 slicing |
| **Multi-Platform Reach** | Douyin personal account only | **Triple-Channel across 6 Platforms**: Douyin Personal (Official CLI) + Douyin Enterprise (OpenAPI v2) + TikTok / Xiaohongshu / Bilibili / Kuaishou / WeChat Channels |
| **AI Agent / MCP** | Manual CLI glue | **11 Native MCP Tools** ready for Claude Desktop, Cursor, Windsurf, Dify, and n8n |

---

## Supported Platforms & Ecosystems

### 1. Short-Video, Livestream & Publishing Support Matrix

| Platform | Official Integration | Link Parse / Transcript | Livestream Capture | AI Viral Lab & `9:16` Clips | Multi-Platform Publish |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Douyin · Personal Account** | **✅ Official `douyin-open-cli` (QR OAuth)** | **✅ Official `video text`** | ✅ | ✅ | **✅ Official CLI Publish** |
| **Douyin · Enterprise / Blue-V** | **✅ Official OpenAPI v2 (OAuth2)** | ✅ | ✅ | ✅ | **✅ Official OpenAPI Publish** |
| **TikTok** | 🔌 Extensible | ✅ | ✅ | ✅ | ✅ *(Playwright)* |
| **Xiaohongshu (RED)** | Local browser session | ✅ *(Metadata/Local)* | — | ✅ | ✅ *(Playwright)* |
| **Bilibili** | Local browser session | ✅ | ✅ | ✅ | ✅ *(Playwright)* |
| **Kuaishou** | Local browser session | ✅ *(Metadata/Local)* | ✅ | ✅ | ✅ *(Playwright)* |
| **WeChat Channels** | Local browser session | 📁 *(Local Upload)* | — | ✅ | ✅ *(Playwright)* |

### 2. Supported AI Models, Agents & OS

| Layer | Supported Stack |
| :--- | :--- |
| **Official Douyin CLI** | `auth login --begin/--complete`, `video list/text/upload/publish`, `comment list/create/reply`, `user profile/follower-count`, `history video/live/comment/search`, `avatar profile` |
| **LLM Providers** | **DeepSeek**, **Qwen**, **OpenAI**, **Local Ollama (100% free offline)**, or any OpenAI-compatible API |
| **Speech-to-Text (ASR)** | **Official `douyin-open-cli video text` (first-priority for Douyin)** → local **faster-whisper** (CUDA/CPU) → Whisper API |
| **MCP Agent Clients** | **Claude Desktop**, **Cursor**, **Windsurf**, **Dify**, **n8n** (11 standard MCP Tools) |
| **Operating Systems** | **Windows 10/11** (`start.bat`), **macOS**, **Linux**, **Docker / Self-Hosted NAS** |

---

## Live Studio Screenshots

### 1. Official Douyin CLI Companion Center (One-Click Install, Official QR Auth, `video text`, Safe Comment Guardrails)
![ReelFlow Douyin CLI Center](./docs/images/preview-douyin-cli.png)

### 2. Studio Overview (One-Click Full Pipeline & Local Engine Telemetry)
![ReelFlow Dashboard](./docs/images/preview-dashboard.png)

### 3. AI Viral Lab (Golden 3s Diagnosis, 5-Axis Score, Storyboard, 3 Rewritten Scripts & SRT Editor)
![ReelFlow AI Workbench](./docs/images/preview-ai-workbench.png)

### 4. Triple-Channel Multi-Platform Publishing Center
![ReelFlow Publish Center](./docs/images/preview-publish.png)

---

## Quick Start (2 Minutes)

### Option 1: One-Click Local Run (Windows / macOS / Linux)

Requires **Python 3.10+**, **Node.js 20+**, and **FFmpeg**:

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow

# Windows (or double-click start.bat)
start.bat

# macOS / Linux
chmod +x start.sh && ./start.sh
```

Open **http://127.0.0.1:8000** — click **One-Click Demo Pipeline** to try the full studio immediately, or open **Douyin CLI** in the sidebar to install & scan-login with the official `douyin-open-cli`.

### Option 2: Docker Compose (PC / Server / Home NAS)

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow
cp .env.example .env

# Core ReelFlow Studio
docker compose up -d

# Full stack with optional Apache-2.0 Douyin/TikTok parser sidecar
docker compose --profile full up -d
```

---

## Connect to Claude Desktop / Cursor (11 Native MCP Tools)

Open **MCP Agent Hub** in the WebUI to copy your machine-specific config and test all **11 MCP Tools** live (`reelflow_douyin_cli_status`, `reelflow_douyin_cli_video_text`, `reelflow_douyin_cli_videos`, `reelflow_analyze_viral`, `reelflow_clip_highlight`, `reelflow_schedule_publish`, etc.):

```json
{
  "mcpServers": {
    "reelflow": {
      "command": "python",
      "args": ["-m", "app.mcp.server"],
      "cwd": "/absolute/path/to/ReelFlow/backend"
    }
  }
}
```

See [docs/mcp-guide.md](./docs/mcp-guide.md), [docs/architecture.md](./docs/architecture.md), and [THIRD_PARTY_LICENSES.md](./THIRD_PARTY_LICENSES.md).

## License & Disclaimer

Licensed under [Apache License 2.0](./LICENSE), integrating strictly with official channels (`douyin-open-cli` / Douyin OpenAPI v2) and permissive (**Apache-2.0 / MIT**) open-source ecosystems. Users are responsible for complying with platform Terms of Service and applicable laws.

If ReelFlow helps you supercharge the new official Douyin CLI, please leave a **Star ⭐**!
