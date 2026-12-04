import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '@/api/client'
import { messages, type Locale } from '@/i18n'
import type { DashboardOverview, PipelineJob } from '@/types'

export interface ToastItem {
  id: number
  kind: 'success' | 'error' | 'info'
  text: string
}

export const useAppStore = defineStore('app', () => {
  const locale = ref<Locale>((localStorage.getItem('reelflow_locale') as Locale) || 'zh')
  const overview = ref<DashboardOverview | null>(null)
  const jobs = ref<PipelineJob[]>([])
  const wsConnected = ref(false)
  const drawerOpen = ref(false)
  const toasts = ref<ToastItem[]>([])
  let ws: WebSocket | null = null
  let reconnectTimer: number | null = null
  let toastSeq = 0

  const t = computed(() => messages[locale.value])
  const runningJobsCount = computed(() =>
    jobs.value.filter((j) => j.status === 'running' || j.status === 'queued').length,
  )

  function toggleLocale() {
    locale.value = locale.value === 'zh' ? 'en' : 'zh'
    localStorage.setItem('reelflow_locale', locale.value)
  }

  function notify(text: string, kind: 'success' | 'error' | 'info' = 'info') {
    const id = ++toastSeq
    toasts.value.push({ id, kind, text })
    window.setTimeout(() => {
      toasts.value = toasts.value.filter((item) => item.id !== id)
    }, 4000)
  }

  async function refreshOverview() {
    try {
      overview.value = await api.getOverview()
      jobs.value = overview.value.recent_jobs
    } catch {
      // Backend might still be booting
    }
  }

  async function refreshJobs() {
    try {
      jobs.value = await api.listJobs()
    } catch {
      // Ignore transient errors
    }
  }

  function upsertJob(job: PipelineJob) {
    const idx = jobs.value.findIndex((j) => j.id === job.id)
    if (idx >= 0) {
      jobs.value[idx] = job
    } else {
      jobs.value.unshift(job)
      if (jobs.value.length > 50) jobs.value.pop()
    }
  }

  function connectWebSocket() {
    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) return
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${proto}//${window.location.host}/ws/events`
    try {
      ws = new WebSocket(wsUrl)
      ws.onopen = () => {
        wsConnected.value = true
      }
      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data)
          if ((msg.type === 'job.created' || msg.type === 'job.updated') && msg.data) {
            const job = msg.data as PipelineJob
            upsertJob(job)
            if (msg.type === 'job.updated' && (job.status === 'completed' || job.status === 'failed')) {
              refreshOverview()
            }
          }
        } catch {
          // Ignore malformed event
        }
      }
      ws.onclose = () => {
        wsConnected.value = false
        if (reconnectTimer) window.clearTimeout(reconnectTimer)
        reconnectTimer = window.setTimeout(connectWebSocket, 3500)
      }
      ws.onerror = () => {
        wsConnected.value = false
      }
    } catch {
      wsConnected.value = false
    }
  }

  return {
    locale,
    t,
    overview,
    jobs,
    wsConnected,
    drawerOpen,
    toasts,
    runningJobsCount,
    toggleLocale,
    notify,
    refreshOverview,
    refreshJobs,
    connectWebSocket,
  }
})
