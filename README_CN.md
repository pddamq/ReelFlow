<div align="center">

# ReelFlow

### 本地优先的 AI 短视频全链路工作台 & MCP Server

**链接解析 · 语音转字幕 · AI 爆款拆解二创 · 直播录播高光切片 · 多平台定时分发**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![CI](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Vue 3](https://img.shields.io/badge/Vue-3.x-4FC08D?logo=vue.js&logoColor=white)](https://vuejs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![MCP Ready](https://img.shields.io/badge/MCP-Ready-8B5CF6)](./docs/mcp-guide.md)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](./docker-compose.yml)

[English](./README.md) | **简体中文**

</div>

---

## 为什么做 ReelFlow？

面向自媒体创作者、直播切片团队与 AI 开发者，**ReelFlow** 将分散在命令行里的视频解析、语音转写、AI 文案拆解、直播高光切片和多平台发布工具，整合为一款**高颜值、纯本地运行、零服务器成本**的现代化开源工作台：

- **纯本地优先（Local-First）**：数据、视频素材、账号 Cookie 和 API Key 全部留在你自己的电脑或 NAS，使用本地家庭网络 IP 与本机算力，大幅降低风控与运维成本。
- **开箱即用的双形态**：
  - **可视化 WebUI（Vue 3 暗黑极简工作台）**：零命令行门槛，支持中英切换、在线视频预览、实时任务日志抽屉。
  - **原生 MCP Server**：直接接入 Claude Desktop、Cursor、Dify、n8n，一句话让 AI 接管全流程。
- **双通道多平台发布**：
  - **官方合规通道**：内置**抖音开放平台 OAuth 2.0 & OpenAPI v2** 完整客户端，企业号/蓝V可直接合规发布与管评。
  - **本地自动化通道**：支持网页端可视化扫码更新登录态、Cookie 验活及多平台（抖音 / 小红书 / B站 / 快手 / 视频号 / TikTok）定时发布排期。
- **严格开源协议合规**：整体采用 **Apache-2.0** 协议，所有可选集成适配层均仅对接 **Apache-2.0 / MIT** 宽松协议生态，无 GPL/AGPL 传染或非商用冲突。

---

## 核心功能一览

1. **📡 素材解析与管理（Studio）**
   - 支持粘贴抖音 / TikTok / B站 链接解析（可无缝挂载 `Douyin_TikTok_Download_API` 微服务或本地 `f2`）、拖拽上传本地视频、或一键用 FFmpeg 生成测试样例视频立即体验。
   - 自动用 `ffprobe` 提取时长、分辨率、码率，用 `ffmpeg` 生成视频封面缩略图。
2. **🧠 AI 爆款拆解与二创工作室（AI Workbench）**
   - 集成 `faster-whisper`（自动检测 CUDA GPU / CPU 降级）与 OpenAI Whisper API，一键抽取口播逐字稿并导出标准 `.srt` / `.vtt` 字幕。
   - 对接任意 OpenAI 兼容模型（**DeepSeek / 通义千问 / OpenAI / 本地 Ollama**），一键输出：**黄金前 3 秒钩子分析、情绪节奏曲线、爆款五维评分、3 种风格的二创口播脚本及爆款标题/标签**。
3. **🎥 直播值守与 AI 高光切片（Live & Clip）**
   - 7×24 监控直播间状态，基于 FFmpeg 执行真实流录制与本地归档；
   - 结合弹幕热词峰值密度 + 语音时间轴自动定位高光时刻，调用 FFmpeg 真实切出原画或 **`9:16` 竖屏** 高光短视频 MP4，可直接在网页播放与下载。
4. **🚀 多平台分发与账号中心（Publish）**
   - 统一管理抖音、小红书、B站、快手、视频号、TikTok 会话状态，内置网页扫码登录状态机、Cookie 导入与有效性校验；
   - 内置后台定时扫描调度器，到点自动触发发布任务；同时支持抖音官方 OpenAPI 一键 OAuth 授权与合规投稿。
5. **🤖 MCP & 开发者生态中心（MCP Hub）**
   - 一键复制 Claude Desktop / Cursor 配置 JSON，并支持在网页上直接调试 8 个内置 MCP Tool。

---

## 两分钟本地部署

### 方式一：本地一键启动（推荐，支持 Windows / macOS / Linux）

提前确保本机已安装 **Python 3.10+**、**Node.js 20+** 与 **FFmpeg**：

```bash
# Windows 直接双击或终端执行
start.bat

# macOS / Linux
chmod +x start.sh && ./start.sh
```

启动后浏览器会自动打开：**http://127.0.0.1:8000**（API 文档位于 **http://127.0.0.1:8000/docs**）。

### 方式二：Docker Compose 一键编排

```bash
cp .env.example .env

# 启动 ReelFlow 核心工作台（前端 + 后端 + SQLite）
docker compose up -d

# 如需同时挂载开源无水印解析微服务（Evil0ctal/Douyin_TikTok_Download_API）
docker compose --profile full up -d
```

### 按需启用本地 Whisper / Playwright 增强能力

核心依赖保持极致轻量，几秒装完；如需开启本机离线 Whisper 转写或浏览器自动化发布：

```bash
pip install -r backend/requirements-ai.txt
playwright install chromium
```

---

## 接入 AI Agent（MCP 协议）

在 Claude Desktop 或 Cursor 的 MCP 配置中添加：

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

配置完成后，直接在对话框里输入：
> *“帮我解析这个抖音链接，提取语音文案，拆解它的爆款前3秒结构，改写一份 AI 科技赛道的口播脚本，并排期明天晚上 8 点发布到抖音和小红书。”*

详细文档见 [docs/mcp-guide.md](./docs/mcp-guide.md) 与 [docs/architecture.md](./docs/architecture.md)。

---

## 致谢与第三方开源协议

本项目遵循严格的松耦合适配器模式，仅对接宽松协议（Apache-2.0 / MIT）的优秀开源生态，完整清单见 [THIRD_PARTY_LICENSES.md](./THIRD_PARTY_LICENSES.md)。

## 免责声明

本项目仅供**技术学习、个人效率提升与合法授权范围内的内容管理**使用。请严格遵守中国及当地法律法规与各目标平台服务条款，切勿用于任何违法违规、侵犯版权或破坏平台正常运营的行为。企业及商用场景请务必使用内置的**抖音开放平台官方 OpenAPI 模式**。

## 开源协议

基于 [Apache License 2.0](./LICENSE) 开源。
