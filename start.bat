@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

title ReelFlow - Local-First AI Short-Video Studio

echo ============================================================
echo   ReelFlow - Local-First AI Short-Video Studio ^& MCP Server
echo ============================================================
echo.

cd /d "%~dp0"

if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [INFO] Created .env from .env.example
    )
)

rem Store venv in ASCII-safe LOCALAPPDATA path to avoid Windows non-ASCII / Desktop DLL issues
set "VENV_DIR=%LOCALAPPDATA%\ReelFlow\venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"

if not exist "%VENV_PY%" (
    echo [1/4] Creating Python virtual environment at %VENV_DIR% ...
    where uv >nul 2>nul
    if not errorlevel 1 (
        uv venv --python 3.12 "%VENV_DIR%"
    ) else (
        python -m venv "%VENV_DIR%"
    )
)

if not exist "%VENV_PY%" (
    echo [ERROR] Failed to initialize Python virtual environment. Please install Python 3.10+ or uv.
    pause
    exit /b 1
)

echo [2/4] Checking Python backend dependencies...
where uv >nul 2>nul
if not errorlevel 1 (
    uv pip install --python "%VENV_PY%" -q -r backend\requirements.txt
) else (
    "%VENV_PY%" -m pip install -q -r backend\requirements.txt
)

if not exist "frontend\dist\index.html" (
    where npm >nul 2>nul
    if not errorlevel 1 (
        echo [3/4] Building Vue 3 frontend bundle...
        pushd frontend
        if not exist "node_modules" call npm install
        call npm run build
        popd
    ) else (
        echo [WARN] npm not found; starting API-only backend on http://127.0.0.1:8000/docs
    )
) else (
    echo [3/4] Frontend bundle already built (frontend\dist).
)

echo [4/4] Starting ReelFlow on http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000
pushd backend
"%VENV_PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
popd
