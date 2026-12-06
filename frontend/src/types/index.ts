export interface EngineStatus {
  service: string
  ffmpeg: boolean
  ffprobe: boolean
  cuda_gpu: boolean
  faster_whisper_installed: boolean
  playwright_installed: boolean
  f2_parser_installed: boolean
  external_parser_api_configured: boolean
  llm_configured: boolean
  llm_provider: string
  llm_model: string
  douyin_cli_installed: boolean
  douyin_cli_binary: string
  douyin_openapi_configured: boolean
}

export interface DouyinCliStatus {
  installed: boolean
  binary_path: string
  version: string
  authenticated: boolean
  auth_data: unknown
  auth_stderr?: string
  safe_mode: boolean
  install: {
    guide_url: string
    platform: string
    windows_powershell: string
    macos_linux_sh: string
    default_windows_path: string
    default_unix_path: string
    notes: string
  }
}

export interface DashboardOverview {
  version: string
  stats: {
    media_assets: number
    transcripts: number
    ai_analyses: number
    highlight_clips: number
    live_rooms: number
    accounts: number
    publish_tasks: number
  }
  engines: EngineStatus
  recent_jobs: PipelineJob[]
}

export interface MediaAsset {
  id: string
  platform: string
  source_url: string
  title: string
  author: string
  description: string
  file_path: string
  video_url: string
  thumbnail_url: string
  duration: number
  width: number
  height: number
  file_size: number
  stats: Record<string, number>
  tags: string[]
  status: string
  parser_adapter: string
  created_at: string
}

export interface TranscriptSegment {
  start: number
  end: number
  text: string
}

export interface Transcript {
  id: string
  media_id: string
  language: string
  engine: string
  model_name: string
  full_text: string
  segments: TranscriptSegment[]
  srt_text: string
  created_at: string
}

export interface AIAnalysis {
  id: string
  media_id: string
  transcript_id: string
  provider: string
  model_name: string
  target_niche: string
  tone: string
  viral_score: number
  scores: Record<string, number>
  summary: string
  golden_3s: {
    hook_type?: string
    original_opening?: string
    why_it_works?: string
    improvement_tip?: string
  }
  storyboard: Array<{
    stage: string
    visual: string
    purpose: string
    tip: string
  }>
  rewrites: Array<{
    style: string
    hook: string
    script: string
    estimated_seconds: number
  }>
  titles: string[]
  hashtags: string[]
  created_at: string
}

export interface LiveRoom {
  id: string
  platform: string
  room_url: string
  streamer_name: string
  auto_record: boolean
  auto_clip: boolean
  status: string
  last_recording_path: string
  last_media_id: string
  danmaku_timeline: Array<{
    second: number
    count: number
    top_words: string[]
  }>
  notes: string
  created_at: string
}

export interface HighlightClip {
  id: string
  media_id: string
  live_room_id: string
  title: string
  reason: string
  start_sec: number
  end_sec: number
  score: number
  vertical: boolean
  burn_subtitles: boolean
  file_path: string
  video_url: string
  thumbnail_url: string
  status: string
  created_at: string
}

export interface AccountSession {
  id: string
  platform: string
  channel_mode: string
  account_name: string
  external_id: string
  scopes: string
  status: string
  expires_at: string | null
  last_checked_at: string | null
  created_at: string
}

export interface PublishTask {
  id: string
  media_id: string
  clip_id: string
  account_id: string
  platform: string
  channel_mode: string
  title: string
  description: string
  tags: string[]
  scheduled_at: string | null
  status: string
  remote_post_id: string
  remote_url: string
  result_log: string
  created_at: string
}

export interface PipelineJob {
  id: string
  job_type: string
  title: string
  target_id: string
  status: string
  progress: number
  message: string
  logs: string[]
  result: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface MCPToolSchema {
  name: string
  description: string
  parameters: Record<string, unknown>
}
