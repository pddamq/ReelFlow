# Contributing to ReelFlow

Thank you for your interest in contributing to **ReelFlow**!

## License Compliance Rule (Important)

ReelFlow is licensed under **Apache-2.0**. To keep the repository clean, permissive,
and safe for both personal and enterprise adoption:

- Only integrate third-party dependencies licensed under **MIT**, **Apache-2.0**, **BSD**, or **ISC**.
- Do **NOT** copy-paste source code from GPL, AGPL, or custom non-commercial repositories.
- External CLI tools (e.g., `ffmpeg`) must remain loosely coupled via subprocesses or HTTP APIs.

## Local Development Setup

```bash
# 1. Backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 2. Frontend (in another terminal)
cd frontend
npm install
npm run dev
```

## Running Tests

```bash
cd backend
pytest -v
```

## Submitting a Pull Request

1. Fork the repository and create your feature branch (`feat/your-feature`).
2. Ensure backend tests (`pytest`) and frontend type-checking/build (`npm run build`) pass.
3. Update `README.md` / `README_CN.md` if you added user-facing capabilities or MCP tools.
4. Open a concise PR describing the motivation and verification steps.
