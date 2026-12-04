"""Multi-platform Account Sessions, QR Login, Official Douyin OAuth2, and Publishing endpoints."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.task_runner import JobContext, task_runner
from app.database import get_db
from app.engines.douyin_openapi import DouyinOpenAPIClient
from app.engines.publish_engine import (
    PLATFORM_META,
    check_account_health,
    confirm_qr_login_session,
    ensure_utc,
    execute_publish_task,
    sanitize_platform,
    start_qr_login_session,
)
from app.models import AccountSession, PublishTask, new_id, utcnow
from app.schemas import (
    AccountSessionOut,
    CreateAccountRequest,
    CreatePublishTaskRequest,
    PublishTaskOut,
    QRLoginConfirmRequest,
    QRLoginStartRequest,
)

router = APIRouter(prefix="/publish", tags=["Publish & Accounts"])


def serialize_account(acc: AccountSession) -> AccountSessionOut:
    return AccountSessionOut(
        id=acc.id,
        platform=acc.platform,
        channel_mode=acc.channel_mode,
        account_name=acc.account_name,
        external_id=acc.external_id,
        scopes=acc.scopes,
        status=acc.status,
        expires_at=acc.expires_at,
        last_checked_at=acc.last_checked_at,
        created_at=acc.created_at,
    )


def serialize_publish_task(t: PublishTask) -> PublishTaskOut:
    return PublishTaskOut(
        id=t.id,
        media_id=t.media_id,
        clip_id=t.clip_id,
        account_id=t.account_id,
        platform=t.platform,
        channel_mode=t.channel_mode,
        title=t.title,
        description=t.description,
        tags=json.loads(t.tags_json or "[]"),
        scheduled_at=t.scheduled_at,
        status=t.status,
        remote_post_id=t.remote_post_id,
        remote_url=t.remote_url,
        result_log=t.result_log,
        created_at=t.created_at,
    )


@router.get("/platforms")
async def list_supported_platforms() -> dict:
    client = DouyinOpenAPIClient()
    return {
        "platforms": PLATFORM_META,
        "douyin_openapi_configured": client.is_configured,
    }


@router.get("/accounts", response_model=list[AccountSessionOut])
async def list_accounts(db: AsyncSession = Depends(get_db)) -> list[AccountSessionOut]:
    rows = (await db.execute(select(AccountSession).order_by(desc(AccountSession.created_at)))).scalars().all()
    return [serialize_account(r) for r in rows]


@router.post("/accounts", response_model=AccountSessionOut)
async def create_account_manual(req: CreateAccountRequest, db: AsyncSession = Depends(get_db)) -> AccountSessionOut:
    settings.ensure_dirs()
    plat = sanitize_platform(req.platform)
    acc_id = new_id("acc")
    cookie_path = ""
    if req.cookie_raw.strip():
        cfile = settings.sessions_dir / f"{acc_id}_{plat}.json"
        cfile.write_text(
            json.dumps(
                {
                    "platform": plat,
                    "account_name": req.account_name,
                    "cookie_raw": req.cookie_raw.strip(),
                    "saved_at": utcnow().isoformat(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        cookie_path = str(cfile)

    acc = AccountSession(
        id=acc_id,
        platform=plat,
        channel_mode=req.channel_mode,
        account_name=req.account_name.strip(),
        external_id=f"{plat}_{acc_id[-6:]}",
        cookie_path=cookie_path,
        scopes="local_upload,schedule" if req.channel_mode == "local_browser" else "user_info,video.create.bind",
        status="connected" if cookie_path else "disconnected",
        expires_at=utcnow() + timedelta(days=14) if cookie_path else None,
        last_checked_at=utcnow(),
    )
    db.add(acc)
    await db.commit()
    await db.refresh(acc)
    return serialize_account(acc)


@router.post("/accounts/qr/start")
async def start_qr_login(req: QRLoginStartRequest) -> dict:
    return start_qr_login_session(req.platform, req.account_name)


@router.post("/accounts/qr/confirm", response_model=AccountSessionOut)
async def confirm_qr_login(req: QRLoginConfirmRequest) -> AccountSessionOut:
    try:
        acc = await confirm_qr_login_session(
            req.session_id,
            cookie_raw=req.cookie_raw,
            account_name=req.account_name,
        )
        return serialize_account(acc)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/accounts/{account_id}/check", response_model=AccountSessionOut)
async def verify_account(account_id: str) -> AccountSessionOut:
    try:
        acc = await check_account_health(account_id)
        return serialize_account(acc)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/accounts/{account_id}")
async def delete_account(account_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    acc = await db.get(AccountSession, account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")
    if acc.cookie_path and Path(acc.cookie_path).exists():
        Path(acc.cookie_path).unlink(missing_ok=True)
    await db.delete(acc)
    await db.commit()
    return {"deleted": True, "id": account_id}


# --- Official Douyin Open Platform OAuth2 Endpoints ---

@router.get("/douyin/oauth/url")
async def get_douyin_oauth_url(
    scopes: str = Query("user_info,video.create.bind,video.list.bind,video.data.bind"),
) -> dict:
    client = DouyinOpenAPIClient()
    return {
        "configured": client.is_configured,
        "oauth_url": client.build_oauth_url(scopes=scopes),
        "redirect_uri": client.redirect_uri,
        "scopes": scopes,
    }


@router.get("/douyin/oauth/callback")
async def douyin_oauth_callback(
    code: str = Query(...),
    state: str = Query("reelflow_oauth"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Official Douyin Open Platform OAuth2 redirect callback handler."""
    client = DouyinOpenAPIClient()
    if not client.is_configured:
        raise HTTPException(
            status_code=400,
            detail="DOUYIN_CLIENT_KEY and DOUYIN_CLIENT_SECRET are not configured in Settings.",
        )

    token_resp = await client.exchange_code_for_token(code)
    data = token_resp.get("data", {})
    access_token = data.get("access_token", "")
    open_id = data.get("open_id", "")
    if not access_token or not open_id:
        raise HTTPException(status_code=400, detail=f"OAuth token exchange failed: {token_resp}")

    nickname = f"抖音开放平台账号_{open_id[-6:]}"
    try:
        profile = await client.get_user_info(access_token, open_id)
        nickname = profile.get("data", {}).get("nickname") or nickname
    except Exception:
        pass

    expires_in = int(data.get("expires_in") or 86400 * 15)
    acc = AccountSession(
        platform="douyin",
        channel_mode="oauth_openapi",
        account_name=nickname,
        external_id=open_id,
        access_token=access_token,
        refresh_token=data.get("refresh_token", ""),
        scopes=data.get("scope", ""),
        status="connected",
        expires_at=utcnow() + timedelta(seconds=expires_in),
        last_checked_at=utcnow(),
    )
    db.add(acc)
    await db.commit()
    await db.refresh(acc)
    return {
        "status": "authorized",
        "state": state,
        "account": serialize_account(acc).model_dump(),
    }


# --- Publishing Tasks ---

@router.get("/tasks", response_model=list[PublishTaskOut])
async def list_publish_tasks(db: AsyncSession = Depends(get_db)) -> list[PublishTaskOut]:
    rows = (await db.execute(select(PublishTask).order_by(desc(PublishTask.created_at)))).scalars().all()
    return [serialize_publish_task(t) for t in rows]


@router.post("/tasks", response_model=PublishTaskOut)
async def create_publish_task(req: CreatePublishTaskRequest, db: AsyncSession = Depends(get_db)) -> PublishTaskOut:
    task = PublishTask(
        media_id=req.media_id,
        clip_id=req.clip_id,
        account_id=req.account_id,
        platform=sanitize_platform(req.platform),
        channel_mode=req.channel_mode,
        title=req.title.strip(),
        description=req.description.strip(),
        tags_json=json.dumps(req.tags, ensure_ascii=False),
        scheduled_at=ensure_utc(req.scheduled_at),
        status="scheduled",
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    if req.publish_now:
        job = await task_runner.create_job("publish", f"Publish to {task.platform}: {task.title[:30]}", target_id=task.id)
        ctx = JobContext(job.id)
        await ctx.update(status="running", progress=15, message="Dispatching publish task...")
        try:
            res = await execute_publish_task(task.id, ctx=ctx)
            await ctx.update(status="completed", progress=100, message=res["status"], result=res)
        except Exception as exc:
            await ctx.update(status="failed", message=str(exc), log=str(exc))
            task.status = "failed"
            task.result_log = str(exc)
            await db.commit()
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        await db.refresh(task)

    return serialize_publish_task(task)


@router.post("/tasks/{task_id}/run", response_model=PublishTaskOut)
async def trigger_publish_now(task_id: str, db: AsyncSession = Depends(get_db)) -> PublishTaskOut:
    task = await db.get(PublishTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Publish task not found")
    job = await task_runner.create_job("publish", f"Publish {task.platform}: {task.title[:30]}", target_id=task.id)
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=20, message="Running publish pipeline...")
    try:
        res = await execute_publish_task(task.id, ctx=ctx)
        await ctx.update(status="completed", progress=100, message=res["status"], result=res)
    except Exception as exc:
        await ctx.update(status="failed", message=str(exc), log=str(exc))
        task.status = "failed"
        task.result_log = str(exc)
        await db.commit()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    await db.refresh(task)
    return serialize_publish_task(task)


@router.delete("/tasks/{task_id}")
async def delete_publish_task(task_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    task = await db.get(PublishTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Publish task not found")
    await db.delete(task)
    await db.commit()
    return {"deleted": True, "id": task_id}
