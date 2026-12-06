<div align="center">

# ReelFlow

### 首批深度集成抖音官方 `douyin-open-cli` 的开源 AI 短视频全链路工作台 & MCP Server

**🔥 2026.12 抢先适配官方 `douyin-open-cli`：个人抖音号零风控扫码授权 · 官方秒提视频逐字稿 · 写操作 `--dry-run` 安全防误发 · AI 爆款拆解 · 直播 9:16 切片 · 6 大平台一键分发**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![CI](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml)
[![Douyin CLI](https://img.shields.io/badge/Douyin_Official_CLI-Native_Support-10B981?logo=tiktok&logoColor=white)](#重磅亮点原生深度集成抖音官方-douyin-open-cli)
[![MCP Server](https://img.shields.io/badge/MCP_Server-11_Tools-8B5CF6)](./docs/mcp-guide.md)
[![Stack](https://img.shields.io/badge/Vue_3_+_FastAPI-Local--First-0ea5e9)](#快速上手2-分钟跑起来)

[English](./README.md) | **简体中文**

</div>

---

## 这个项目是干嘛的？

一句话看懂：**ReelFlow 是抖音官方 `douyin-open-cli` 的超级可视化伴侣，更是一台装在你自己电脑上的「开源 AI 短视频工厂」**。

2026 年 12 月，抖音开放平台正式推出官方命令行工具 **`douyin-open-cli`**，首次向**个人账号**敞开了合规命令行大门。但直接对着黑框敲命令依然有门槛，也没有画面剪辑、爆款拆解和跨平台能力。

**ReelFlow 直接把官方 `douyin-open-cli` 融进了高颜值暗黑 WebUI 工作台 + AI 引擎 + MCP Server**：
- **不用黑框敲命令**：网页里点一下就能完成**官方抖音 App 扫码授权**、秒提视频逐字稿、查作品/评论/浏览历史与 AI 分身。
- **把官方 CLI 变成完整生产力闭环**：拿到官方逐字稿 → 一键让 DeepSeek/通义千问/Ollama **拆解黄金前 3 秒 & 生成 3 套二创脚本** → FFmpeg 自动切出 **9:16 竖屏高光** → 通过**三通道合规引擎**一键发布到抖音及小红书/B站/快手/视频号/TikTok。
- **100% 纯本地运行，零服务器费用**：视频、SQLite 数据库、会话凭据全留你本机，隐私安全、告别野路子爬虫封号风险。

---

## 重磅亮点：原生深度集成抖音官方 `douyin-open-cli`

> 为什么单用官方 CLI 还不够，需要 **ReelFlow + `douyin-open-cli`**？

| 对比维度 | 裸用官方 `douyin-open-cli` | **ReelFlow v0.2 + `douyin-open-cli`** |
| :--- | :--- | :--- |
| **安装与扫码体验** | 手敲终端命令、找本地二维码文件路径 | **网页一键安装 + 弹窗直显官方二维码 + 轮询确认登录**（自动同步到本地发布账号） |
| **提取逐字稿后** | 吐出一坨原始 JSON 文本 | **`video text` 秒提逐字稿 → 一键导入 AI 工作室 → 自动输出爆款评分、黄金 3 秒与 3 套改写脚本** |
| **写操作防误发安全** | 容易因 AI 幻觉误传 `--yes` 发错内容 | **内置强制安全护栏**：评论与发布默认 `--dry-run` 可视化预检，人工点确认才发 `--yes` |
| **视频处理与直播切片** | 不包含剪辑与录播能力 | **内置 FFmpeg 引擎**：直播值守录播 + 弹幕峰值检测 + 一键裁出 9:16 竖屏高光 MP4 |
| **多平台覆盖** | 仅限抖音个人号 | **三通道覆盖 6 大平台**：抖音个人号（官方 CLI）+ 抖音企业号（官方 OpenAPI v2）+ 小红书/B站/快手/视频号/TikTok |
| **AI Agent 生态** | 需自行拼装 Skill 与工作流 | **原生暴露 11 个标准 MCP Tools**，Claude Desktop / Cursor / Dify 一句话串起全链路 |

---

## 支持哪些平台？（三通道能力全景表）

### 1. 短视频 / 直播 / 分发平台支持矩阵

| 平台 | 官方渠道支持 | 链接解析 / 逐字稿 | 直播监控 & 录播 | AI 爆款拆解 & 9:16 切片 | 定时多平台发布 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **抖音 · 个人号（重点支持）** | **✅ 官方 `douyin-open-cli`（零风控扫码）** | **✅ 官方 `video text` 秒提** | ✅ | ✅ | **✅ 官方 CLI 直发** |
| **抖音 · 企业号 / 蓝 V** | **✅ 官方 OpenAPI v2 (OAuth2)** | ✅ | ✅ | ✅ | **✅ 官方 OpenAPI 直发** |
| **TikTok** | 🔌 可扩展 | ✅ | ✅ | ✅ | ✅ *(Playwright)* |
| **小红书 (Xiaohongshu)** | 本地浏览器会话 | ✅ *(元数据/本地)* | — | ✅ | ✅ *(Playwright)* |
| **哔哩哔哩 (Bilibili)** | 本地浏览器会话 | ✅ | ✅ | ✅ | ✅ *(Playwright)* |
| **快手 (Kuaishou)** | 本地浏览器会话 | ✅ *(元数据/本地)* | ✅ | ✅ | ✅ *(Playwright)* |
| **微信视频号 (Channels)** | 本地浏览器会话 | 📁 *(本地导入)* | — | ✅ | ✅ *(Playwright)* |

### 2. 支持的大模型、AI 客户端与运行环境

| 生态维度 | 支持清单 |
| :--- | :--- |
| **抖音官方 CLI 能力** | `auth login --begin/--complete`、`video list/text/upload/publish`、`comment list/create/reply`、`user profile/follower-count`、`history video/live/comment/search`、`avatar profile` |
| **大语言模型（LLM）** | **DeepSeek**、**通义千问 (Qwen)**、**OpenAI**、**本地 Ollama（完全免费离线）**，及任意 OpenAI 兼容接口 |
| **语音转文字（ASR）** | **抖音官方 `video text`（抖音链接优先零成本秒提）** → 本地 **faster-whisper**（自动 CUDA/CPU）→ Whisper API |
| **AI Agent 客户端（MCP）** | **Claude Desktop**、**Cursor**、**Windsurf**、**Dify**、**n8n**（11 个标准 MCP Tools） |
| **运行平台 / 系统** | **Windows 10/11**（双击 `start.bat`）、**macOS**、**Linux**、**Docker / 家庭 NAS** |

---

## 界面实机预览

### 1. 官方抖音 CLI 可视化伴侣中心（一键安装 + 官方扫码 + 秒提逐字稿 + 评论安全预检）
![ReelFlow Douyin CLI Center](./docs/images/preview-douyin-cli.png)

### 2. 工作台总览（一键全链路演示 + 引擎健康监控）
![ReelFlow Dashboard](./docs/images/preview-dashboard.png)

### 3. AI 爆款拆解 & 二创工作室（黄金 3 秒 + 五维评分 + 分镜表 + 3 套脚本 + SRT 编辑器）
![ReelFlow AI Workbench](./docs/images/preview-ai-workbench.png)

### 4. 三通道多平台分发中心（官方抖音 CLI + 官方企业 OpenAPI + 本地跨平台排期）
![ReelFlow Publish Center](./docs/images/preview-publish.png)

---

## 快速上手（2 分钟跑起来）

### 方式一：本地一键启动（Windows / macOS / Linux，无需 Docker）

确保电脑已安装 **Python 3.10+**、**Node.js 20+** 与 **FFmpeg**：

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow

# Windows：直接双击 start.bat，或终端运行
start.bat

# macOS / Linux
chmod +x start.sh && ./start.sh
```

打开 **http://127.0.0.1:8000**：
1. 想零配置体验完整流水线 → 首页点击 **「一键跑通全链路演示」**；
2. 想立刻接入抖音官方 CLI → 左侧进入 **「官方抖音 CLI」** → 点击 **「一键安装官方 CLI」** → 点击 **「抖音 App 官方扫码登录」** 即可合规开玩！

### 方式二：Docker Compose 一键部署（服务器 / 家庭 NAS）

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow
cp .env.example .env

# 启动 ReelFlow 核心工作台
docker compose up -d

# 完整版（同时挂载开源 Apache-2.0 无水印视频解析 Sidecar）
docker compose --profile full up -d
```

---

## 接入 Claude Desktop / Cursor（原生 11 个 MCP Tools）

打开本地工作台 **「MCP Agent 中心」** 即可一键复制适配你本机的配置 JSON，并在线调试全部 **11 个 MCP Tools**（含 `reelflow_douyin_cli_status`、`reelflow_douyin_cli_video_text`、`reelflow_douyin_cli_videos`、`reelflow_analyze_viral`、`reelflow_clip_highlight`、`reelflow_schedule_publish` 等）：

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

配置好后直接对 AI 说：
> *“用抖音官方 CLI 提取这条视频的逐字稿，拆解它的黄金前 3 秒结构，按 AI 效率赛道写三套二创脚本，再拉取我最近 10 条抖音作品帮我做数据复盘。”*

详细文档：[docs/mcp-guide.md](./docs/mcp-guide.md) · [docs/architecture.md](./docs/architecture.md) · [THIRD_PARTY_LICENSES.md](./THIRD_PARTY_LICENSES.md)

---

## 免责声明与开源协议

本项目基于 **Apache-2.0** 协议开源，严格仅对接官方通道（`douyin-open-cli` / 抖音 OpenAPI v2）与宽松开源协议生态（Apache-2.0 / MIT）。请遵守当地法律法规与各平台服务条款；通过官方 `douyin-open-cli` 执行的操作由账号本人授权与承担责任，请善用内置的 `--dry-run` 预检护栏。

如果 ReelFlow 帮你第一时间用上了抖音官方 CLI 并且提升了创作效率，欢迎点一颗 **Star ⭐** 支持持续更新！
