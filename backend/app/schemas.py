"""Pydantic v2 request and response schemas for ReelFlow API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, model_validator


# --- Media & Parsing ---

class ParseVideoRequest(BaseModel):
    url: str = Field(..., min_length=4, description="Douyin / TikTok / Bilibili share text or URL")
    download: bool = Field(True, description="Whether to download media locally when accessible")
    custom_title: str | None = None


class CreateDemoMediaRequest(BaseModel):
    title: str = Field("AI 短视频爆款拆解测试样例", description="Demo video title")
    duration: int = Field(14, ge=4, le=60, description="Duration in seconds")


class FullPipelineRequest(BaseModel):
    target_niche: str = Field("AI科技与效率工具")
    tone: str = Field("干货犀利")
    auto_clip: bool = True
    vertical_clip: bool = True


class MediaAssetOut(BaseModel):
    id: str
    platform: str
    source_url: str
    title: str
    author: str
    description: str
    file_path: str
    video_url: str = ""
    thumbnail_url: str = ""
    duration: float
    width: int
    height: int
    file_size: int
    stats: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    status: str
    parser_adapter: str
    created_at: datetime


# --- AI Transcription & Viral Analysis ---

class TranscribeRequest(BaseModel):
    media_id: str
    language: str = Field("zh", description="Language code e.g. zh, en, auto")
    model_name: str | None = None


class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str


class TranscriptOut(BaseModel):
    id: str
    media_id: str
    language: str
    engine: str
    model_name: str
    full_text: str
    segments: list[TranscriptSegment] = Field(default_factory=list)
    srt_text: str
    created_at: datetime


class UpdateTranscriptRequest(BaseModel):
    segments: list[TranscriptSegment]


class ViralAnalyzeRequest(BaseModel):
    media_id: str
    target_niche: str = Field("科技与AI工具", description="Target vertical for script rewrites")
    tone: str = Field("干货犀利", description="Desired rewrite tone")
    custom_transcript: str | None = None


class AIAnalysisOut(BaseModel):
    id: str
    media_id: str
    transcript_id: str
    provider: str
    model_name: str
    target_niche: str
    tone: str
    viral_score: int
    scores: dict[str, int] = Field(default_factory=dict)
    summary: str
    golden_3s: dict[str, Any] = Field(default_factory=dict)
    storyboard: list[dict[str, Any]] = Field(default_factory=list)
    rewrites: list[dict[str, Any]] = Field(default_factory=list)
    titles: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    created_at: datetime


# --- Live Monitoring & Highlight Clipping ---

class LiveRoomCreate(BaseModel):
    platform: str = Field("douyin")
    room_url: str = Field(..., min_length=4)
    streamer_name: str = Field("演示直播间")
    auto_record: bool = True
    auto_clip: bool = True
    notes: str = ""


class LiveRecordStartRequest(BaseModel):
    duration_seconds: int = Field(12, ge=4, le=3600, description="Max duration for test/demo or timed capture")
    simulate_if_offline: bool = Field(
        True,
        description="If stream URL is unreachable/demo, synthesize a local FFmpeg recording with danmaku peaks",
    )


class LiveRoomOut(BaseModel):
    id: str
    platform: str
    room_url: str
    streamer_name: str
    auto_record: bool
    auto_clip: bool
    status: str
    last_recording_path: str
    last_media_id: str
    danmaku_timeline: list[dict[str, Any]] = Field(default_factory=list)
    notes: str
    created_at: datetime


class CreateHighlightClipRequest(BaseModel):
    media_id: str
    live_room_id: str = ""
    title: str = Field("高光切片")
    reason: str = Field("手动/AI定位高能片段")
    start_sec: float = Field(..., ge=0)
    end_sec: float = Field(..., gt=0)
    vertical: bool = True
    burn_subtitles: bool = False

    @model_validator(mode="after")
    def validate_time_range(self) -> "CreateHighlightClipRequest":
        if self.end_sec <= self.start_sec:
            raise ValueError("end_sec must be greater than start_sec")
        return self


class AutoDetectHighlightsRequest(BaseModel):
    media_id: str
    live_room_id: str = ""
    clip_count: int = Field(2, ge=1, le=6)
    clip_duration: float = Field(5.0, ge=2.0, le=60.0)
    vertical: bool = True


class HighlightClipOut(BaseModel):
    id: str
    media_id: str
    live_room_id: str
    title: str
    reason: str
    start_sec: float
    end_sec: float
    score: int
    vertical: bool
    burn_subtitles: bool
    file_path: str
    video_url: str = ""
    thumbnail_url: str = ""
    status: str
    created_at: datetime


# --- Accounts & Multi-Platform Publishing ---

class CreateAccountRequest(BaseModel):
    platform: str = Field(..., description="douyin|xiaohongshu|bilibili|kuaishou|channels|tiktok")
    channel_mode: str = Field("local_browser", description="local_browser|oauth_openapi")
    account_name: str = Field(..., min_length=1)
    cookie_raw: str = ""


class AccountSessionOut(BaseModel):
    id: str
    platform: str
    channel_mode: str
    account_name: str
    external_id: str
    scopes: str
    status: str
    expires_at: datetime | None
    last_checked_at: datetime | None
    created_at: datetime


class QRLoginStartRequest(BaseModel):
    platform: str = Field("douyin")
    account_name: str = Field("我的抖音账号")


class QRLoginConfirmRequest(BaseModel):
    session_id: str
    cookie_raw: str = ""
    account_name: str | None = None


class CreatePublishTaskRequest(BaseModel):
    media_id: str = ""
    clip_id: str = ""
    account_id: str = ""
    platform: str = Field("douyin")
    channel_mode: str = Field("local_browser")
    title: str = Field(..., min_length=1)
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    scheduled_at: datetime | None = None
    publish_now: bool = False


class PublishTaskOut(BaseModel):
    id: str
    media_id: str
    clip_id: str
    account_id: str
    platform: str
    channel_mode: str
    title: str
    description: str
    tags: list[str] = Field(default_factory=list)
    scheduled_at: datetime | None
    status: str
    remote_post_id: str
    remote_url: str
    result_log: str
    created_at: datetime


# --- Jobs & Settings ---

class PipelineJobOut(BaseModel):
    id: str
    job_type: str
    title: str
    target_id: str
    status: str
    progress: int
    message: str
    logs: list[str] = Field(default_factory=list)
    result: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class UpdateSettingsRequest(BaseModel):
    values: dict[str, Any]


class MCPToolInvokeRequest(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
