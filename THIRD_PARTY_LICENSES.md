# Third-Party Licenses & Ecosystem Attribution

ReelFlow adopts a **clean, loosely-coupled adapter architecture** so that every
integrated open-source tool or optional dependency strictly uses permissive
licenses (**Apache-2.0** or **MIT**), avoiding copyleft (GPL/AGPL) or
non-commercial license conflicts.

## Integrated / Supported Ecosystem Projects (Optional Adapters)

| Project | Repository | License | Integration Mode |
| :--- | :--- | :--- | :--- |
| **Douyin_TikTok_Download_API** | https://github.com/Evil0ctal/Douyin_TikTok_Download_API | Apache-2.0 | External HTTP Microservice Adapter (Docker Compose optional profile) |
| **f2 (Fast Downloader)** | https://github.com/Johnserf-Seed/f2 | Apache-2.0 | Optional Python package adapter (`requirements-ai.txt`) |
| **DouyinLiveRecorder** | https://github.com/ihmily/DouyinLiveRecorder | MIT | Compatible configuration & stream recording adapter |
| **faster-whisper** | https://github.com/SYSTRAN/faster-whisper | MIT | Optional local ASR Python dependency |
| **social-auto-upload** | https://github.com/dreammis/social-auto-upload | MIT | Compatible Playwright session & multi-platform publisher adapter |
| **MoneyPrinterTurbo** | https://github.com/harry0703/MoneyPrinterTurbo | MIT | Optional video synthesis workflow inspiration & bridge |
| **Douyin Open Platform API** | https://developer.open-douyin.com | Official API | Official OAuth 2.0 & OpenAPI v2 compliant client |

## Core Runtime Dependencies

- **FastAPI** — MIT License
- **SQLAlchemy** — MIT License
- **Pydantic** — MIT License
- **httpx** — BSD-3-Clause License
- **Vue 3 / Vite / Pinia / Vue Router** — MIT License
- **Tailwind CSS / Lucide Icons** — MIT / ISC License
- **FFmpeg** — Invoked strictly as an external CLI subprocess (not statically linked).

> If you believe any attribution is missing or inaccurate, please open an issue
> or pull request and we will update it promptly.
