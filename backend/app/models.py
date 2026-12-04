"""SQLAlchemy ORM models for ReelFlow."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str = "") -> str:
    uid = uuid.uuid4().hex[:12]
    return f"{prefix}_{uid}" if prefix else uid


class MediaAsset(Base):
    __tablename__ = "media_assets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("med"))
    platform: Mapped[str] = mapped_column(String(32), default="local")  # douyin|tiktok|bilibili|local|live
    source_url: Mapped[str] = mapped_column(Text, default="")
    title: Mapped[str] = mapped_column(String(255), default="Untitled Video")
    author: Mapped[str] = mapped_column(String(128), default="Local Creator")
    description: Mapped[str] = mapped_column(Text, default="")
    file_path: Mapped[str] = mapped_column(Text, default="")
    thumbnail_path: Mapped[str] = mapped_column(Text, default="")
    audio_path: Mapped[str] = mapped_column(Text, default="")
    duration: Mapped[float] = mapped_column(Float, default=0.0)
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    stats_json: Mapped[str] = mapped_column(Text, default="{}")  # likes, comments, shares, plays
    tags_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="ready")  # pending|downloading|ready|failed
    parser_adapter: Mapped[str] = mapped_column(String(64), default="local")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Transcript(Base):
    __tablename__ = "transcripts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("tr"))
    media_id: Mapped[str] = mapped_column(String(32), ForeignKey("media_assets.id", ondelete="CASCADE"), index=True)
    language: Mapped[str] = mapped_column(String(16), default="zh")
    engine: Mapped[str] = mapped_column(String(64), default="faster-whisper")
    model_name: Mapped[str] = mapped_column(String(64), default="small")
    full_text: Mapped[str] = mapped_column(Text, default="")
    segments_json: Mapped[str] = mapped_column(Text, default="[]")  # [{start, end, text}]
    srt_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("ai"))
    media_id: Mapped[str] = mapped_column(String(32), ForeignKey("media_assets.id", ondelete="CASCADE"), index=True)
    transcript_id: Mapped[str] = mapped_column(String(32), default="")
    provider: Mapped[str] = mapped_column(String(64), default="template")
    model_name: Mapped[str] = mapped_column(String(128), default="local-heuristic")
    target_niche: Mapped[str] = mapped_column(String(128), default="通用短视频")
    tone: Mapped[str] = mapped_column(String(64), default="干货犀利")
    viral_score: Mapped[int] = mapped_column(Integer, default=80)
    scores_json: Mapped[str] = mapped_column(Text, default="{}")  # hook, pacing, emotion, value, cta
    summary: Mapped[str] = mapped_column(Text, default="")
    golden_3s_json: Mapped[str] = mapped_column(Text, default="{}")
    storyboard_json: Mapped[str] = mapped_column(Text, default="[]")
    rewrites_json: Mapped[str] = mapped_column(Text, default="[]")
    titles_json: Mapped[str] = mapped_column(Text, default="[]")
    hashtags_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LiveRoom(Base):
    __tablename__ = "live_rooms"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("live"))
    platform: Mapped[str] = mapped_column(String(32), default="douyin")
    room_url: Mapped[str] = mapped_column(Text)
    streamer_name: Mapped[str] = mapped_column(String(128), default="Streamer")
    auto_record: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_clip: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(32), default="idle")  # idle|monitoring|recording|stopped|error
    last_recording_path: Mapped[str] = mapped_column(Text, default="")
    last_media_id: Mapped[str] = mapped_column(String(32), default="")
    danmaku_json: Mapped[str] = mapped_column(Text, default="[]")  # [{second, count, top_words}]
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class HighlightClip(Base):
    __tablename__ = "highlight_clips"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("clip"))
    media_id: Mapped[str] = mapped_column(String(32), ForeignKey("media_assets.id", ondelete="CASCADE"), index=True)
    live_room_id: Mapped[str] = mapped_column(String(32), default="")
    title: Mapped[str] = mapped_column(String(255), default="Highlight Clip")
    reason: Mapped[str] = mapped_column(Text, default="")
    start_sec: Mapped[float] = mapped_column(Float, default=0.0)
    end_sec: Mapped[float] = mapped_column(Float, default=10.0)
    score: Mapped[int] = mapped_column(Integer, default=85)
    vertical: Mapped[bool] = mapped_column(Boolean, default=True)
    burn_subtitles: Mapped[bool] = mapped_column(Boolean, default=False)
    file_path: Mapped[str] = mapped_column(Text, default="")
    thumbnail_path: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="ready")  # pending|rendering|ready|failed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AccountSession(Base):
    __tablename__ = "account_sessions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("acc"))
    platform: Mapped[str] = mapped_column(String(32), index=True)  # douyin|xiaohongshu|bilibili|kuaishou|channels|tiktok
    channel_mode: Mapped[str] = mapped_column(String(32), default="local_browser")  # local_browser|oauth_openapi
    account_name: Mapped[str] = mapped_column(String(128), default="Creator Account")
    external_id: Mapped[str] = mapped_column(String(128), default="")
    cookie_path: Mapped[str] = mapped_column(Text, default="")
    access_token: Mapped[str] = mapped_column(Text, default="")
    refresh_token: Mapped[str] = mapped_column(Text, default="")
    scopes: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(32), default="disconnected")  # connected|expired|pending_qr|disconnected
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PublishTask(Base):
    __tablename__ = "publish_tasks"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("pub"))
    media_id: Mapped[str] = mapped_column(String(32), default="")
    clip_id: Mapped[str] = mapped_column(String(32), default="")
    account_id: Mapped[str] = mapped_column(String(32), default="")
    platform: Mapped[str] = mapped_column(String(32), default="douyin")
    channel_mode: Mapped[str] = mapped_column(String(32), default="local_browser")  # local_browser|oauth_openapi
    title: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    tags_json: Mapped[str] = mapped_column(Text, default="[]")
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="scheduled")  # draft|scheduled|publishing|published|failed
    remote_post_id: Mapped[str] = mapped_column(String(128), default="")
    remote_url: Mapped[str] = mapped_column(Text, default="")
    result_log: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PipelineJob(Base):
    __tablename__ = "pipeline_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("job"))
    job_type: Mapped[str] = mapped_column(String(64))  # parse|transcribe|analyze|clip|live_record|publish|full_pipeline
    title: Mapped[str] = mapped_column(String(255))
    target_id: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(32), default="queued")  # queued|running|completed|failed
    progress: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str] = mapped_column(Text, default="")
    logs_json: Mapped[str] = mapped_column(Text, default="[]")
    result_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value_json: Mapped[str] = mapped_column(Text, default="\"\"")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
