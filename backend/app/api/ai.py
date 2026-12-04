"""AI Transcription, Subtitle Editing/Export, and Viral Script Analysis endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.task_runner import JobContext, task_runner
from app.database import get_db
from app.engines.ai_engine import analyze_viral_media
from app.engines.transcribe_engine import build_srt, build_vtt, transcribe_media
from app.models import AIAnalysis, Transcript
from app.schemas import (
    AIAnalysisOut,
    TranscribeRequest,
    TranscriptOut,
    TranscriptSegment,
    UpdateTranscriptRequest,
    ViralAnalyzeRequest,
)

router = APIRouter(prefix="/ai", tags=["AI Workbench"])


def serialize_transcript(tr: Transcript) -> TranscriptOut:
    raw_segs = json.loads(tr.segments_json or "[]")
    return TranscriptOut(
        id=tr.id,
        media_id=tr.media_id,
        language=tr.language,
        engine=tr.engine,
        model_name=tr.model_name,
        full_text=tr.full_text,
        segments=[TranscriptSegment(**s) for s in raw_segs],
        srt_text=tr.srt_text,
        created_at=tr.created_at,
    )


def serialize_analysis(a: AIAnalysis) -> AIAnalysisOut:
    return AIAnalysisOut(
        id=a.id,
        media_id=a.media_id,
        transcript_id=a.transcript_id,
        provider=a.provider,
        model_name=a.model_name,
        target_niche=a.target_niche,
        tone=a.tone,
        viral_score=a.viral_score,
        scores=json.loads(a.scores_json or "{}"),
        summary=a.summary,
        golden_3s=json.loads(a.golden_3s_json or "{}"),
        storyboard=json.loads(a.storyboard_json or "[]"),
        rewrites=json.loads(a.rewrites_json or "[]"),
        titles=json.loads(a.titles_json or "[]"),
        hashtags=json.loads(a.hashtags_json or "[]"),
        created_at=a.created_at,
    )


@router.post("/transcribe", response_model=TranscriptOut)
async def create_transcript(req: TranscribeRequest) -> TranscriptOut:
    job = await task_runner.create_job("transcribe", f"Transcribe {req.media_id}", target_id=req.media_id)
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=10, message="Starting speech-to-text...")
    try:
        tr = await transcribe_media(req.media_id, language=req.language, model_name=req.model_name, ctx=ctx)
        await ctx.update(status="completed", progress=100, message=f"Transcribed ({tr.engine})", result={"transcript_id": tr.id})
        return serialize_transcript(tr)
    except ValueError as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/transcripts/{media_id}", response_model=list[TranscriptOut])
async def list_transcripts(media_id: str, db: AsyncSession = Depends(get_db)) -> list[TranscriptOut]:
    rows = (
        await db.execute(
            select(Transcript).where(Transcript.media_id == media_id).order_by(desc(Transcript.created_at))
        )
    ).scalars().all()
    return [serialize_transcript(r) for r in rows]


@router.put("/transcript/{transcript_id}", response_model=TranscriptOut)
async def update_transcript_segments(
    transcript_id: str,
    req: UpdateTranscriptRequest,
    db: AsyncSession = Depends(get_db),
) -> TranscriptOut:
    tr = await db.get(Transcript, transcript_id)
    if not tr:
        raise HTTPException(status_code=404, detail="Transcript not found")
    segs = [s.model_dump() for s in req.segments]
    tr.segments_json = json.dumps(segs, ensure_ascii=False)
    tr.full_text = "\n".join(s["text"] for s in segs)
    tr.srt_text = build_srt(segs)
    await db.commit()
    await db.refresh(tr)
    return serialize_transcript(tr)


@router.get("/transcript/{transcript_id}/export/{fmt}")
async def export_subtitles(transcript_id: str, fmt: str, db: AsyncSession = Depends(get_db)) -> PlainTextResponse:
    tr = await db.get(Transcript, transcript_id)
    if not tr:
        raise HTTPException(status_code=404, detail="Transcript not found")
    segs = json.loads(tr.segments_json or "[]")
    if fmt.lower() == "vtt":
        content = build_vtt(segs)
        ext = "vtt"
    else:
        content = tr.srt_text or build_srt(segs)
        ext = "srt"
    return PlainTextResponse(
        content=content,
        headers={"Content-Disposition": f'attachment; filename="{tr.media_id}.{ext}"'},
    )


@router.post("/analyze", response_model=AIAnalysisOut)
async def run_viral_analysis(req: ViralAnalyzeRequest) -> AIAnalysisOut:
    job = await task_runner.create_job("analyze", f"AI Viral Analysis ({req.target_niche})", target_id=req.media_id)
    ctx = JobContext(job.id)
    await ctx.update(status="running", progress=15, message="Running viral deconstruction...")
    try:
        analysis = await analyze_viral_media(
            req.media_id,
            target_niche=req.target_niche,
            tone=req.tone,
            custom_transcript=req.custom_transcript,
            ctx=ctx,
        )
        await ctx.update(
            status="completed",
            progress=100,
            message=f"Viral score {analysis.viral_score}/100 ({analysis.provider})",
            result={"analysis_id": analysis.id},
        )
        return serialize_analysis(analysis)
    except ValueError as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        await ctx.update(status="failed", message=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/analyses/{media_id}", response_model=list[AIAnalysisOut])
async def list_analyses(media_id: str, db: AsyncSession = Depends(get_db)) -> list[AIAnalysisOut]:
    rows = (
        await db.execute(
            select(AIAnalysis).where(AIAnalysis.media_id == media_id).order_by(desc(AIAnalysis.created_at))
        )
    ).scalars().all()
    return [serialize_analysis(r) for r in rows]
