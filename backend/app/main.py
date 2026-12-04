"""ReelFlow FastAPI ASGI application entry point.

Serves:
- REST API under `/api/v1/*` and OpenAPI Swagger docs under `/docs`
- WebSocket real-time event stream under `/ws/events`
- Built Vue 3 Single-Page Application from `frontend/dist` when present
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api.router import api_router
from app.config import settings
from app.core.events import event_hub
from app.core.task_runner import task_runner
from app.database import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.ensure_dirs()
    await init_db()
    task_runner.start_scheduler(interval_seconds=settings.publisher_scan_interval_seconds)
    try:
        yield
    finally:
        await task_runner.stop_scheduler()


def create_app() -> FastAPI:
    app = FastAPI(
        title="ReelFlow API",
        version=__version__,
        description="Local-First AI Short-Video Studio & MCP Server (Apache-2.0)",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.websocket("/ws/events")
    async def ws_events(websocket: WebSocket) -> None:
        await event_hub.connect(websocket)
        try:
            while True:
                # Keepalive listener (client can send ping or stay passive)
                await websocket.receive_text()
        except WebSocketDisconnect:
            await event_hub.disconnect(websocket)
        except Exception:
            await event_hub.disconnect(websocket)

    # Mount compiled Vue 3 frontend bundle when available
    dist_dir = settings.frontend_dist_dir
    assets_dir = dist_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        if full_path.startswith(("api/", "ws/", "docs", "openapi.json", "redoc")):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        index_html = dist_dir / "index.html"
        if index_html.exists():
            candidate = (dist_dir / full_path).resolve()
            if full_path and candidate.is_file() and candidate.is_relative_to(dist_dir.resolve()):
                return FileResponse(str(candidate))
            return FileResponse(str(index_html))
        return JSONResponse(
            {
                "service": "ReelFlow Backend",
                "version": __version__,
                "docs": "/docs",
                "hint": "Frontend bundle not built yet. Run `cd frontend && npm install && npm run build` or `npm run dev`.",
            }
        )

    return app


app = create_app()
