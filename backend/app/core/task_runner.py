"""Async pipeline job tracker and scheduled-publish background daemon."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from sqlalchemy import select

from app.core.events import event_hub
from app.database import session_scope
from app.models import PipelineJob, PublishTask, utcnow


class JobContext:
    """Passed to background tasks to report structured progress and real-time logs."""

    def __init__(self, job_id: str) -> None:
        self.job_id = job_id

    async def update(
        self,
        *,
        progress: int | None = None,
        message: str | None = None,
        log: str | None = None,
        status: str | None = None,
        result: dict[str, Any] | None = None,
    ) -> None:
        async with session_scope() as session:
            job = await session.get(PipelineJob, self.job_id)
            if not job:
                return
            if progress is not None:
                job.progress = max(0, min(100, progress))
            if message is not None:
                job.message = message
            if status is not None:
                job.status = status
            if log:
                logs = json.loads(job.logs_json or "[]")
                ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
                logs.append(f"[{ts}] {log}")
                job.logs_json = json.dumps(logs[-100:], ensure_ascii=False)
            if result is not None:
                job.result_json = json.dumps(result, ensure_ascii=False, default=str)
            job.updated_at = utcnow()
            snapshot = serialize_job(job)

        await event_hub.broadcast("job.updated", snapshot)


def serialize_job(job: PipelineJob) -> dict[str, Any]:
    return {
        "id": job.id,
        "job_type": job.job_type,
        "title": job.title,
        "target_id": job.target_id,
        "status": job.status,
        "progress": job.progress,
        "message": job.message,
        "logs": json.loads(job.logs_json or "[]"),
        "result": json.loads(job.result_json or "{}"),
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }


class TaskRunner:
    def __init__(self) -> None:
        self._tasks: set[asyncio.Task[Any]] = set()
        self._scheduler_task: asyncio.Task[Any] | None = None
        self._stop_event = asyncio.Event()

    async def create_job(
        self,
        job_type: str,
        title: str,
        target_id: str = "",
        initial_message: str = "Queued",
    ) -> PipelineJob:
        async with session_scope() as session:
            job = PipelineJob(
                job_type=job_type,
                title=title,
                target_id=target_id,
                status="queued",
                progress=0,
                message=initial_message,
                logs_json=json.dumps([f"[init] {title}"], ensure_ascii=False),
            )
            session.add(job)
            await session.flush()
            snapshot = serialize_job(job)
            job_id = job.id

        await event_hub.broadcast("job.created", snapshot)
        async with session_scope() as session:
            created = await session.get(PipelineJob, job_id)
            assert created is not None
            return created

    def launch(
        self,
        job_id: str,
        coro_fn: Callable[[JobContext], Awaitable[dict[str, Any] | None]],
    ) -> asyncio.Task[Any]:
        async def _wrapper() -> None:
            ctx = JobContext(job_id)
            await ctx.update(status="running", progress=5, message="Running...", log="Task started")
            try:
                result = await coro_fn(ctx)
                await ctx.update(
                    status="completed",
                    progress=100,
                    message="Completed",
                    log="Task completed successfully",
                    result=result or {},
                )
            except Exception as exc:
                await ctx.update(
                    status="failed",
                    message=str(exc),
                    log=f"Task failed: {exc}",
                )

        task = asyncio.create_task(_wrapper())
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    def start_scheduler(self, interval_seconds: int = 30) -> None:
        if self._scheduler_task is not None and not self._scheduler_task.done():
            return
        self._stop_event.clear()
        self._scheduler_task = asyncio.create_task(self._scheduler_loop(interval_seconds))

    async def stop_scheduler(self) -> None:
        self._stop_event.set()
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
            self._scheduler_task = None

    async def _scheduler_loop(self, interval_seconds: int) -> None:
        from app.engines.publish_engine import ensure_utc, execute_publish_task

        while not self._stop_event.is_set():
            try:
                now = utcnow()
                due_ids: list[str] = []
                async with session_scope() as session:
                    stmt = select(PublishTask).where(
                        PublishTask.status == "scheduled",
                        PublishTask.scheduled_at.is_not(None),
                    )
                    rows = (await session.execute(stmt)).scalars().all()
                    for row in rows:
                        sched_utc = ensure_utc(row.scheduled_at)
                        if sched_utc is not None and sched_utc <= now:
                            # Atomically claim the task so it cannot be triggered twice
                            row.status = "publishing"
                            row.updated_at = now
                            due_ids.append(row.id)

                for task_id in due_ids:
                    job = await self.create_job(
                        job_type="publish",
                        title=f"Scheduled Publish {task_id}",
                        target_id=task_id,
                    )
                    self.launch(job.id, lambda ctx, tid=task_id: execute_publish_task(tid, ctx))
            except Exception:
                pass

            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=interval_seconds)
            except asyncio.TimeoutError:
                continue


task_runner = TaskRunner()
