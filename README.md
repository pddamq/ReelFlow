<div align="center">

# ReelFlow

### Open-Source, Local-First AI Short-Video Studio & Multi-Platform Publisher

**Supports Douyin · TikTok · Xiaohongshu · Bilibili · Kuaishou · WeChat Channels**  
**Ingest Videos → Extract Subtitles → AI Viral Hook Deconstruction → Live Auto-Clipping → Multi-Platform Scheduling — All on Your Own Machine**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![CI](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Vue 3](https://img.shields.io/badge/Vue-3.x-4FC08D?logo=vue.js&logoColor=white)](https://vuejs.org)
[![MCP Ready](https://img.shields.io/badge/MCP_Server-8_Tools-8B5CF6)](./docs/mcp-guide.md)
[![OS](https://img.shields.io/badge/OS-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Docker-0ea5e9)](#quick-start-2-minutes)

**English** | [简体中文](./README_CN.md)

</div>

---

## What Does ReelFlow Do?

In plain English: **ReelFlow is a free, self-hosted AI short-video factory that runs directly on your PC or home NAS.**

Short-video creators normally juggle 5+ disconnected tools: a downloader website, a subtitle app, ChatGPT for script rewriting, FFmpeg/CapCut for vertical `9:16` clipping, and manually uploading to every social platform one by one.

**ReelFlow unifies the entire pipeline into one sleek local WebUI — plus a native MCP Server for AI Agents:**
- **100% Local-First & Zero Server Bills**: Your videos, SQLite database, platform cookies, and API keys stay strictly on your own disk using your own home IP and CPU/GPU.
- **Human + AI Agent Dual Control**: Click through the modern dark Vue 3 studio yourself, OR connect **Claude Desktop / Cursor / Dify** via **MCP** and automate the whole workflow with one sentence.
- **Zero-Config Demo Out of the Box**: Works immediately even without paid API keys (includes real FFmpeg processing, `9:16` vertical slicing, subtitle editor, and heuristic viral analysis); plug in DeepSeek, Qwen, OpenAI, or local Ollama anytime for full LLM power.

---

## Supported Platforms & Ecosystems

### 1. Short-Video, Livestream & Publishing Platforms

| Platform | URL Parsing / Ingest | Livestream Capture | Subtitles & AI Viral Analysis | `9:16` Auto Highlight Clip | Local QR / Scheduled Publish | Official OpenAPI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Douyin (抖音)** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ *(Built-in OAuth2 + v2 API)* |
| **TikTok** | ✅ | ✅ | ✅ | ✅ | ✅ | 🔌 *(Extensible)* |
| **Xiaohongshu (小红书)** | ✅ *(Metadata/Local)* | — | ✅ | ✅ | ✅ | — |
| **Bilibili (B站)** | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| **Kuaishou (快手)** | ✅ *(Metadata/Local)* | ✅ | ✅ | ✅ | ✅ | — |
| **WeChat Channels (视频号)** | 📁 *(Local Upload)* | — | ✅ | ✅ | ✅ | — |
| **Any Local MP4/MOV/MKV** | ✅ *(Drag & Drop)* | — | ✅ | ✅ | ✅ | — |

> - **Watermark-free Douyin/TikTok parsing**: Run `docker compose --profile full up -d` to launch the optional Apache-2.0 parser sidecar (`Douyin_TikTok_Download_API`), or drag-and-drop local videos directly.
> - **Dual-Channel Publishing**: Use Local Browser Automation (Playwright + web QR login) for personal workflows, OR switch to the built-in **Official Douyin Open Platform API v2** for compliant enterprise / Blue-V publishing.

### 2. Supported AI Models, Agents & Operating Systems

| Category | Supported Stack |
| :--- | :--- |
| **LLM Providers** | **DeepSeek**, **Qwen (DashScope)**, **OpenAI**, **Local Ollama (100% free offline)**, or any OpenAI-compatible API |
| **Speech-to-Text (ASR)** | **faster-whisper** (local offline, auto CUDA GPU / CPU fallback), OpenAI-compatible Whisper API |
| **AI Agent Clients (MCP)** | **Claude Desktop**, **Cursor**, **Windsurf**, **Dify**, **n8n** (8 built-in MCP Tools) |
| **Operating Systems** | **Windows 10/11** (`start.bat`), **macOS**, **Linux**, **Docker / Self-Hosted NAS** |

---

## Live Studio Screenshots

### 1. Studio Overview (One-Click Full Pipeline & Local Engine Telemetry)
![ReelFlow Dashboard](./docs/images/preview-dashboard.png)

### 2. AI Viral Lab (Golden 3s Hook Diagnosis, 5-Axis Scoring, Storyboard, 3 Rewrite Scripts & SRT Editor)
![ReelFlow AI Workbench](./docs/images/preview-ai-workbench.png)

### 3. Multi-Platform Publishing Center (Web QR Pairing, Official Douyin OAuth2 & Scheduled Queue)
![ReelFlow Publish Center](./docs/images/preview-publish.png)

---

## What Can You Build / Automate With It?

1. **Viral Breakdown & Script Rewriting**: Paste a video link or upload an MP4 → extract timestamped subtitles (editable + `.srt`/`.vtt` export) → generate a 5-axis viral score, Golden First 3 Seconds diagnosis, pacing storyboard, 3 ready-to-shoot rewritten scripts, and viral titles/hashtags.
2. **Livestream Recording & `9:16` Vertical Highlight Slicing**: Monitor Douyin / TikTok / Bilibili / Kuaishou livestreams, capture via FFmpeg, visualize danmaku peak intensity, and slice real `9:16` vertical MP4 clips (with optional synced subtitle burn-in).
3. **One-Person Multi-Platform Publishing**: Bind accounts across 6 platforms with web QR pairing + session health checks, schedule posts in a local background queue, or publish compliantly through Douyin OpenAPI v2.
4. **Hands-Free AI Agent Orchestration (MCP)**: Tell Claude or Cursor:
   > *"Parse this Douyin video, extract its transcript, deconstruct the 3-second hook, rewrite 3 scripts for the AI tools niche, slice a 5-second vertical highlight, and schedule it for tomorrow at 8 PM."*

---

## Quick Start (2 Minutes)

### Option 1: One-Click Local Launch (Windows / macOS / Linux)

Make sure **Python 3.10+**, **Node.js 20+**, and **FFmpeg** are installed:

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow

# Windows (or double-click start.bat)
start.bat

# macOS / Linux
chmod +x start.sh && ./start.sh
```

Open **http://127.0.0.1:8000** and click **One-Click Demo Pipeline** to test the entire studio immediately with zero API keys required.

### Option 2: Docker Compose (PC / Server / Home NAS)

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow
cp .env.example .env

# Core ReelFlow Studio (WebUI + API + SQLite + MCP)
docker compose up -d

# Full stack with optional Apache-2.0 Douyin/TikTok parser sidecar
docker compose --profile full up -d
```

### Optional Local Whisper & Playwright Extras

```bash
pip install -r backend/requirements-ai.txt
playwright install chromium
```

---

## Connect to Claude Desktop / Cursor via MCP

Add to your MCP config (or open **MCP Agent Hub** inside the WebUI to copy your exact local config and test all 8 tools live in the browser):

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

See [docs/mcp-guide.md](./docs/mcp-guide.md) and [docs/architecture.md](./docs/architecture.md) for full details.

---

## Clean Permissive Licensing & Credits

ReelFlow is licensed under **Apache-2.0** and integrates strictly with permissive (**Apache-2.0 / MIT**) open-source ecosystems — safe for both personal and commercial self-hosted use. See [THIRD_PARTY_LICENSES.md](./THIRD_PARTY_LICENSES.md) for complete attribution.

## Disclaimer

ReelFlow is intended for educational use, personal creator productivity, and authorized content management. Users are responsible for complying with applicable laws and platform Terms of Service. For commercial Douyin automation, please use the built-in **Official Douyin Open Platform API** mode.

If ReelFlow saves you time, please consider giving it a **Star ⭐**!
