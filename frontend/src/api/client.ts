import type {
  AIAnalysis,
  AccountSession,
  DashboardOverview,
  DouyinCliStatus,
  HighlightClip,
  LiveRoom,
  MCPToolSchema,
  MediaAsset,
  PipelineJob,
  PublishTask,
  Transcript,
  TranscriptSegment,
} from '@/types'

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const isForm = options.body instanceof FormData
  const headers: Record<string, string> = {
    ...(isForm ? {} : { 'Content-Type': 'application/json' }),
    ...((options.headers as Record<string, string>) || {}),
  }

  const resp = await fetch(url, { ...options, headers })
  if (!resp.ok) {
    let detail = `HTTP ${resp.status}`
    try {
      const err = await resp.json()
      detail = err.detail || JSON.stringify(err)
    } catch {
      detail = await resp.text()
    }
    throw new Error(detail)
  }
  return resp.json() as Promise<T>
}

export const api = {
  // Dashboard
  getOverview: () => request<DashboardOverview>('/api/v1/dashboard/overview'),

  // Official Douyin Open CLI (Dec 2026 Personal Account Official Channel)
  getDouyinCliStatus: () => request<DouyinCliStatus>('/api/v1/douyin-cli/status'),
  installDouyinCli: () =>
    request<{ ok: boolean; binary_path?: string; stdout?: string; stderr?: string; error?: string }>(
      '/api/v1/douyin-cli/install',
      { method: 'POST' },
    ),
  beginDouyinCliLogin: () =>
    request<{
      ok: boolean
      installed: boolean
      qr_image: string
      qr_image_path: string
      validity_note: string
      data: unknown
      stderr?: string
    }>('/api/v1/douyin-cli/auth/begin', { method: 'POST' }),
  completeDouyinCliLogin: () =>
    request<{
      ok: boolean
      login_status: string
      retry_after_seconds?: number
      synced_account_id?: string
      data: unknown
      stderr?: string
    }>('/api/v1/douyin-cli/auth/complete', { method: 'POST' }),
  logoutDouyinCli: () => request<{ ok: boolean }>('/api/v1/douyin-cli/auth/logout', { method: 'POST' }),
  getDouyinCliProfile: () =>
    request<{ ok: boolean; installed: boolean; profile: unknown; followers: unknown; stderr?: string }>(
      '/api/v1/douyin-cli/profile',
    ),
  listDouyinCliVideos: (count = 10) =>
    request<{ ok: boolean; installed: boolean; data: unknown; stderr?: string }>(
      `/api/v1/douyin-cli/videos?count=${count}`,
    ),
  extractDouyinCliText: (target: string, import_to_studio = true, custom_title = '') =>
    request<{
      ok: boolean
      installed: boolean
      text: string
      segments: Array<{ start: number; end: number; text: string }>
      imported_media_id: string
      imported_transcript_id: string
      stderr?: string
      data: unknown
    }>('/api/v1/douyin-cli/video/text', {
      method: 'POST',
      body: JSON.stringify({ target, import_to_studio, custom_title }),
    }),
  listDouyinCliComments: (item_id: string, count = 20) =>
    request<{ ok: boolean; data: unknown; stderr?: string }>(
      `/api/v1/douyin-cli/comments?item_id=${encodeURIComponent(item_id)}&count=${count}`,
    ),
  replyDouyinCliComment: (payload: {
    item_id: string
    comment_id?: string
    content: string
    dry_run: boolean
    confirm: boolean
  }) =>
    request<{ ok: boolean; dry_run: boolean; guardrail_note: string; data: unknown; stderr?: string }>(
      '/api/v1/douyin-cli/comments/reply',
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  getDouyinCliHistory: (kind: string, count = 20) =>
    request<{ ok: boolean; data: unknown; stderr?: string }>(
      `/api/v1/douyin-cli/history/${encodeURIComponent(kind)}?count=${count}`,
    ),
  getDouyinCliAvatar: () =>
    request<{ ok: boolean; data: unknown; stderr?: string }>('/api/v1/douyin-cli/avatar'),

  // Media
  listMedia: () => request<MediaAsset[]>('/api/v1/media'),
  parseMedia: (url: string, download = true, custom_title?: string) =>
    request<MediaAsset>('/api/v1/media/parse', {
      method: 'POST',
      body: JSON.stringify({ url, download, custom_title }),
    }),
  createDemoMedia: (title = 'AI 短视频爆款拆解测试样例', duration = 14) =>
    request<MediaAsset>('/api/v1/media/demo', {
      method: 'POST',
      body: JSON.stringify({ title, duration }),
    }),
  uploadMedia: (file: File, title = '', platform = 'local') => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('title', title)
    fd.append('platform', platform)
    return request<MediaAsset>('/api/v1/media/upload', { method: 'POST', body: fd })
  },
  runFullPipeline: (mediaId: string, payload: { target_niche: string; tone: string; auto_clip: boolean; vertical_clip: boolean }) =>
    request<{ job_id: string; status: string }>(`/api/v1/media/${mediaId}/full-pipeline`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteMedia: (mediaId: string) => request<{ deleted: boolean }>(`/api/v1/media/${mediaId}`, { method: 'DELETE' }),

  // AI Workbench
  transcribe: (media_id: string, language = 'zh') =>
    request<Transcript>('/api/v1/ai/transcribe', {
      method: 'POST',
      body: JSON.stringify({ media_id, language }),
    }),
  listTranscripts: (mediaId: string) => request<Transcript[]>(`/api/v1/ai/transcripts/${mediaId}`),
  updateTranscript: (transcriptId: string, segments: TranscriptSegment[]) =>
    request<Transcript>(`/api/v1/ai/transcript/${transcriptId}`, {
      method: 'PUT',
      body: JSON.stringify({ segments }),
    }),
  analyzeViral: (payload: { media_id: string; target_niche: string; tone: string; custom_transcript?: string }) =>
    request<AIAnalysis>('/api/v1/ai/analyze', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listAnalyses: (mediaId: string) => request<AIAnalysis[]>(`/api/v1/ai/analyses/${mediaId}`),

  // Live & Highlights
  listLiveRooms: () => request<LiveRoom[]>('/api/v1/live/rooms'),
  createLiveRoom: (payload: { platform: string; room_url: string; streamer_name: string; auto_record: boolean; auto_clip: boolean; notes?: string }) =>
    request<LiveRoom>('/api/v1/live/rooms', { method: 'POST', body: JSON.stringify(payload) }),
  recordLiveRoom: (roomId: string, duration_seconds = 12, simulate_if_offline = true) =>
    request<{ room_id: string; media_id: string; mode: string; duration: number }>(`/api/v1/live/rooms/${roomId}/record`, {
      method: 'POST',
      body: JSON.stringify({ duration_seconds, simulate_if_offline }),
    }),
  deleteLiveRoom: (roomId: string) => request<{ deleted: boolean }>(`/api/v1/live/rooms/${roomId}`, { method: 'DELETE' }),
  listClips: (mediaId?: string) =>
    request<HighlightClip[]>(mediaId ? `/api/v1/live/clips?media_id=${encodeURIComponent(mediaId)}` : '/api/v1/live/clips'),
  createClip: (payload: {
    media_id: string
    live_room_id?: string
    title: string
    reason?: string
    start_sec: number
    end_sec: number
    vertical: boolean
    burn_subtitles?: boolean
  }) => request<HighlightClip>('/api/v1/live/clips', { method: 'POST', body: JSON.stringify(payload) }),
  autoDetectClips: (payload: {
    media_id: string
    live_room_id?: string
    clip_count: number
    clip_duration: number
    vertical: boolean
  }) => request<HighlightClip[]>('/api/v1/live/clips/auto-detect', { method: 'POST', body: JSON.stringify(payload) }),
  deleteClip: (clipId: string) => request<{ deleted: boolean }>(`/api/v1/live/clips/${clipId}`, { method: 'DELETE' }),

  // Publish & Accounts
  listPlatforms: () =>
    request<{ platforms: Record<string, { name: string; creator_url: string; supports_openapi: string }>; douyin_openapi_configured: boolean }>(
      '/api/v1/publish/platforms',
    ),
  listAccounts: () => request<AccountSession[]>('/api/v1/publish/accounts'),
  startQrLogin: (platform: string, account_name: string) =>
    request<{
      session_id: string
      platform: string
      account_name: string
      creator_url: string
      qr_image: string
      playwright_ready: boolean
      instructions: string
    }>('/api/v1/publish/accounts/qr/start', {
      method: 'POST',
      body: JSON.stringify({ platform, account_name }),
    }),
  confirmQrLogin: (session_id: string, cookie_raw = '', account_name?: string) =>
    request<AccountSession>('/api/v1/publish/accounts/qr/confirm', {
      method: 'POST',
      body: JSON.stringify({ session_id, cookie_raw, account_name }),
    }),
  checkAccount: (accountId: string) =>
    request<AccountSession>(`/api/v1/publish/accounts/${accountId}/check`, { method: 'POST' }),
  deleteAccount: (accountId: string) =>
    request<{ deleted: boolean }>(`/api/v1/publish/accounts/${accountId}`, { method: 'DELETE' }),
  getDouyinOAuthUrl: () =>
    request<{ configured: boolean; oauth_url: string; redirect_uri: string; scopes: string }>(
      '/api/v1/publish/douyin/oauth/url',
    ),
  listPublishTasks: () => request<PublishTask[]>('/api/v1/publish/tasks'),
  createPublishTask: (payload: {
    media_id?: string
    clip_id?: string
    account_id?: string
    platform: string
    channel_mode: string
    title: string
    description?: string
    tags: string[]
    scheduled_at?: string | null
    publish_now: boolean
  }) => request<PublishTask>('/api/v1/publish/tasks', { method: 'POST', body: JSON.stringify(payload) }),
  runPublishTaskNow: (taskId: string) =>
    request<PublishTask>(`/api/v1/publish/tasks/${taskId}/run`, { method: 'POST' }),
  deletePublishTask: (taskId: string) =>
    request<{ deleted: boolean }>(`/api/v1/publish/tasks/${taskId}`, { method: 'DELETE' }),

  // Jobs
  listJobs: () => request<PipelineJob[]>('/api/v1/jobs'),

  // Settings & MCP
  getSettings: () =>
    request<{
      values: Record<string, unknown>
      presets: Array<{ id: string; label: string; base_url: string; model: string }>
      data_dir: string
    }>('/api/v1/settings'),
  updateSettings: (values: Record<string, unknown>) =>
    request<{ updated: string[]; values: Record<string, unknown> }>('/api/v1/settings', {
      method: 'PUT',
      body: JSON.stringify({ values }),
    }),
  getMcpInfo: () =>
    request<{
      protocol: string
      transport: string
      tools: MCPToolSchema[]
      claude_desktop_config: Record<string, unknown>
    }>('/api/v1/mcp/info'),
  invokeMcpTool: (tool_name: string, argumentsObj: Record<string, unknown>) =>
    request<{ ok: boolean; tool: string; result: unknown }>('/api/v1/mcp/invoke', {
      method: 'POST',
      body: JSON.stringify({ tool_name, arguments: argumentsObj }),
    }),
}
