<div align="center">

# ReelFlow

### 开源、免费、纯本地运行的「AI 短视频创作 & 多平台自动发布工作台」

**支持 抖音 · TikTok · 小红书 · B站 · 快手 · 微信视频号**  
**从链接解析 → 语音提字幕 → AI 拆解爆款脚本 → 直播录播切片 → 多平台定时发布，一站搞定**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![CI](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/pddamq/ReelFlow/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Vue 3](https://img.shields.io/badge/Vue-3.x-4FC08D?logo=vue.js&logoColor=white)](https://vuejs.org)
[![MCP Ready](https://img.shields.io/badge/MCP_Server-8_Tools-8B5CF6)](./docs/mcp-guide.md)
[![OS](https://img.shields.io/badge/OS-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Docker-0ea5e9)](#快速上手2-分钟跑起来)

[English](./README.md) | **简体中文**

</div>

---

## 这个项目是干嘛的？

一句话概括：**ReelFlow 是一个装在你自己电脑或 NAS 上的「私人 AI 短视频工厂」**。

做短视频的人通常要同时打开 5、6 个零散工具：找网站下无水印视频 → 用剪映提字幕 → 把文案粘给 ChatGPT/DeepSeek 改写 → 用 FFmpeg 切竖屏 → 再逐个登录抖音、小红书、B站上传发布。

**ReelFlow 把整条链路整合进一个高颜值本地网页工作台**，并且：
- **完全运行在你自己电脑上（零服务器成本）**：视频素材、账号 Cookie 和 API 密钥 100% 存在你本地磁盘，走你自己的家庭网络 IP，隐私安全且不易触发机房风控。
- **人机双入口**：普通创作者直接用**可视化暗黑网页后台**点按钮操作；AI 玩家和开发者还可以通过内置的 **MCP Server**，让 **Claude / Cursor / Dify** 用一句话自动接管整个流程。
- **开箱即用**：不填任何付费 API Key 也能立刻体验完整界面、FFmpeg 真实视频处理、9:16 高光切片与本地启发式爆款拆解；填入任意大模型 Key（DeepSeek / 通义千问 / OpenAI / 本地 Ollama）即刻升级深度 AI 创作。

---

## 支持哪些平台？（能力全景表）

### 1. 短视频 / 直播 / 发布平台支持矩阵

| 平台 | 链接解析入库 | 直播间监控 & 录播 | 字幕提取 & AI 爆款拆解 | 9:16 竖屏高光切片 | 网页扫码 & 定时分发 | 官方合规 OpenAPI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **抖音 (Douyin)** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ *(内置 OAuth2 + OpenAPI v2)* |
| **TikTok** | ✅ | ✅ | ✅ | ✅ | ✅ | 🔌 *(预留扩展)* |
| **小红书 (Xiaohongshu)** | ✅ *(元数据/本地)* | — | ✅ | ✅ | ✅ | — |
| **哔哩哔哩 (Bilibili)** | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| **快手 (Kuaishou)** | ✅ *(元数据/本地)* | ✅ | ✅ | ✅ | ✅ | — |
| **微信视频号 (Channels)** | 📁 *(支持本地导入)* | — | ✅ | ✅ | ✅ | — |
| **本地任意 MP4/MOV/MKV** | ✅ *(拖拽直接上传)* | — | ✅ | ✅ | ✅ | — |

> **说明**：
> - **抖音 / TikTok 无水印直链下载**：通过 `docker compose --profile full up -d` 可一键挂载开源 Apache-2.0 解析容器（`Douyin_TikTok_Download_API`），或在设置页填写你自建的解析服务地址；也可以直接拖拽上传任意本地视频文件。
> - **双通道发布架构**：个人创作者可用「本地浏览器自动化 + 网页扫码保存会话」；企业号 / 蓝 V 商家可直接切换到内置的「**抖音开放平台官方 OpenAPI v2**」实现 100% 官方合规发布。

### 2. 支持的大模型、AI 客户端与运行环境

| 生态维度 | 支持清单 |
| :--- | :--- |
| **大语言模型（LLM）** | **DeepSeek**、**通义千问 (Qwen/DashScope)**、**OpenAI (GPT-4o)**、**本地 Ollama（完全免费离线）**，以及任何 OpenAI 兼容接口 |
| **语音转文字（ASR）** | **faster-whisper**（本地免费离线，自动识别 NVIDIA CUDA GPU / CPU 降级）、OpenAI 兼容 Whisper API |
| **AI Agent 客户端（MCP）** | **Claude Desktop**、**Cursor**、**Windsurf**、**Dify**、**n8n**（内置 8 个标准 MCP Tools） |
| **运行平台 / 系统** | **Windows 10/11**（双击 `start.bat` 一键启动）、**macOS**、**Linux**、**Docker / 家庭 NAS**（群晖、飞牛、Unraid） |

---

## 界面实机预览

### 1. 工作台总览（一键跑通全链路 + 本地引擎状态监控）
![ReelFlow Dashboard](./docs/images/preview-dashboard.png)

### 2. AI 爆款拆解 & 二创工作室（黄金前 3 秒分析 + 五维评分 + 分镜拆解 + 3 套脚本 + 字幕编辑器）
![ReelFlow AI Workbench](./docs/images/preview-ai-workbench.png)

### 3. 多平台分发中心（网页扫码绑定 + 官方抖音 OpenAPI OAuth 授权 + 定时发布排期）
![ReelFlow Publish Center](./docs/images/preview-publish.png)

---

## 你能用它做什么？（4 大核心场景）

1. **🔥 拆解对标爆款 & 一键写二创脚本**
   - 粘贴视频链接或上传 MP4 → 自动抽音生成带时间轴字幕（支持网页在线修改 + 导出 `.srt` / `.vtt`）→ AI 一键输出**爆款五维评分、黄金前 3 秒吸睛拆解、分镜节奏表、3 套不同风格口播二创脚本及爆款标题/标签**。
2. **🎥 直播间自动录播 & 9:16 高光切片**
   - 添加抖音 / TikTok / B站 / 快手直播间监控，使用 FFmpeg 录制归档并生成弹幕热词峰值曲线；自动定位高能片段，真实调用 FFmpeg 一键裁出 **`9:16` 竖屏 MP4 成片**（支持烧录对齐字幕），网页直接播放下载。
3. **🚀 一个人管理 6 个平台的定时发布**
   - 告别手动复制 F12 Cookie：支持网页端扫码绑定多平台账号，本地安全保存会话并一键检测有效性；支持定时排期队列自动触发发布，也支持抖音企业号通过**官方 OpenAPI v2** 合规投稿。
4. **🤖 让 Claude / Cursor 一句话帮你干活（MCP）**
   - 配置好内置 MCP Server 后，直接在 AI 对话框里输入：
     > *“帮我解析这条抖音视频，提取字幕，按 AI 科技赛道改写三套爆款口播脚本，切出前 5 秒竖屏高光，并排期明晚 8 点发到抖音和小红书。”*

---

## 快速上手（2 分钟跑起来）

### 方式一：本地一键启动（Windows / macOS / Linux，无需 Docker）

确保电脑已安装 **Python 3.10+**、**Node.js 20+** 与 **FFmpeg**：

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow

# Windows：直接双击 start.bat，或在终端执行
start.bat

# macOS / Linux
chmod +x start.sh && ./start.sh
```

启动后浏览器会自动打开：**http://127.0.0.1:8000**（进入首页点一下 **「一键跑通全链路演示」**，无需任何配置即可立刻看到完整效果！）。

### 方式二：Docker Compose 一键部署（适合服务器 / 家庭 NAS）

```bash
git clone https://github.com/pddamq/ReelFlow.git
cd ReelFlow
cp .env.example .env

# 仅启动 ReelFlow 工作台（前端 + 后端 + SQLite）
docker compose up -d

# 完整版：同时一键挂载开源无水印视频解析微服务（Apache-2.0）
docker compose --profile full up -d
```

### 按需启用本地离线 Whisper / Playwright 自动投稿

默认核心依赖极简轻快（几秒安装完毕）；如需开启本机离线语音识别或浏览器自动上传，再按需执行：

```bash
pip install -r backend/requirements-ai.txt
playwright install chromium
```

---

## 接入 Claude Desktop / Cursor（MCP 协议）

将下方配置添加到你的 MCP 客户端（也可以打开本地工作台的 **「MCP Agent 中心」** 一键复制适配你本机路径的 JSON，并直接在网页在线调试 8 个 Tool）：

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

详细接入教程见 [docs/mcp-guide.md](./docs/mcp-guide.md)，系统架构设计见 [docs/architecture.md](./docs/architecture.md)。

---

## 常见问题（FAQ）

- **Q：没有大模型 API Key 或没有独立显卡能用吗？**
  - **可以。** 没填 API Key 时系统内置本地启发式分析器，能完整跑通界面、字幕编辑、FFmpeg 切片和发布排期；填上 DeepSeek（极便宜）或连接本机 Ollama 后即可解锁完整大模型深度拆解。没有 GPU 时 Whisper 会自动降级到 CPU 运行。
- **Q：支持商业使用或二次开发吗？**
  - **完全支持。** 本项目采用宽松的 **Apache-2.0** 开源协议，且所有可选集成适配器严格只对接 **Apache-2.0 / MIT** 生态项目（详见 [THIRD_PARTY_LICENSES.md](./THIRD_PARTY_LICENSES.md)），无 GPL/AGPL 传染或非商用协议冲突。
- **Q：我的账号 Cookie 和 API 密钥安全吗？**
  - 所有数据库（SQLite）、视频素材、Cookie 会话和密钥 100% 存储在你本地 `data/` 目录，不经过任何第三方中转服务器。

---

## 免责声明与开源协议

本项目仅供**技术学习、个人创作效率提升与合法授权范围内的内容管理**使用。请严格遵守当地法律法规与各平台服务条款；商业及企业级抖音接入请优先使用内置的**抖音开放平台官方 OpenAPI 模式**。

基于 [Apache License 2.0](./LICENSE) 开源。如果这个项目帮到了你，欢迎点一颗 **Star ⭐** 支持持续更新！
