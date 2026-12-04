#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "============================================================"
echo "  ReelFlow - Local-First AI Short-Video Studio & MCP Server"
echo "============================================================"

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "[INFO] Created .env from .env.example"
fi

if [ ! -d "backend/.venv" ]; then
  echo "[1/4] Creating Python virtual environment..."
  python3 -m venv backend/.venv
fi

# shellcheck disable=SC1091
source backend/.venv/bin/activate

echo "[2/4] Installing backend dependencies..."
pip install -q -r backend/requirements.txt

if [ ! -f "frontend/dist/index.html" ]; then
  if command -v npm >/dev/null 2>&1; then
    echo "[3/4] Building Vue 3 frontend..."
    (cd frontend && ([ -d node_modules ] || npm install) && npm run build)
  else
    echo "[WARN] npm not found; starting backend API only."
  fi
else
  echo "[3/4] Frontend bundle ready."
fi

echo "[4/4] Starting ReelFlow at http://127.0.0.1:8000 ..."
cd backend
exec uvicorn app.main:app --host 127.0.0.1 --port 8000
