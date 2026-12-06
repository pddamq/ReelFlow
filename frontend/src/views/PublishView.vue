<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  CheckCircle2,
  ExternalLink,
  Play,
  QrCode,
  RefreshCw,
  Send,
  ShieldCheck,
  Trash2,
  X,
} from 'lucide-vue-next'
import { api } from '@/api/client'
import StatusBadge from '@/components/StatusBadge.vue'
import { useAppStore } from '@/stores/app'
import type { AccountSession, HighlightClip, MediaAsset, PublishTask } from '@/types'

const route = useRoute()
const router = useRouter()
const store = useAppStore()

const accounts = ref<AccountSession[]>([])
const tasks = ref<PublishTask[]>([])
const assets = ref<MediaAsset[]>([])
const clips = ref<HighlightClip[]>([])
const douyinOauth = ref<{ configured: boolean; oauth_url: string; scopes: string } | null>(null)

// QR Modal
const qrModalOpen = ref(false)
const qrPlatform = ref('douyin')
const qrAccountName = ref('我的抖音创作号')
const qrCookieRaw = ref('')
const qrSession = ref<{
  session_id: string
  qr_image: string
  creator_url: string
  instructions: string
  playwright_ready: boolean
} | null>(null)
const qrLoading = ref(false)

// Publish Form
const formPlatform = ref('douyin')
const formChannel = ref('local_browser')
const formMediaId = ref('')
const formClipId = ref('')
const formAccountId = ref('')
const formTitle = ref('')
const formDesc = ref('')
const formTags = ref('#AI效率工具 #短视频工作流 #开源神器')
const formScheduledAt = ref('')
const publishing = ref(false)

const platformOptions = [
  { id: 'douyin', label: '抖音 Douyin' },
  { id: 'xiaohongshu', label: '小红书 Xiaohongshu' },
  { id: 'bilibili', label: '哔哩哔哩 Bilibili' },
  { id: 'kuaishou', label: '快手 Kuaishou' },
  { id: 'channels', label: '微信视频号' },
  { id: 'tiktok', label: 'TikTok' },
]

async function refreshAll() {
  const [accs, tks, meds, clps, oauth] = await Promise.all([
    api.listAccounts(),
    api.listPublishTasks(),
    api.listMedia(),
    api.listClips(),
    api.getDouyinOAuthUrl(),
  ])
  accounts.value = accs
  tasks.value = tks
  assets.value = meds
  clips.value = clps
  douyinOauth.value = oauth
  if (!formMediaId.value || !meds.some((m) => m.id === formMediaId.value)) {
    formMediaId.value = meds[0]?.id || ''
  }
  if (formAccountId.value && !accs.some((a) => a.id === formAccountId.value)) {
    formAccountId.value = accs[0]?.id || ''
  } else if (!formAccountId.value && accs.length > 0) {
    formAccountId.value = accs[0].id
  }
}

onMounted(async () => {
  await refreshAll()
  if (route.query.media_id) formMediaId.value = String(route.query.media_id)
  if (route.query.title) formTitle.value = String(route.query.title)
  if (route.query.tags) formTags.value = String(route.query.tags).split(',').join(' ')
})

async function openQrLogin() {
  qrModalOpen.value = true
  qrSession.value = null
  await generateQr()
}

async function generateQr() {
  qrLoading.value = true
  try {
    qrSession.value = await api.startQrLogin(qrPlatform.value, qrAccountName.value || '创作者账号')
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    qrLoading.value = false
  }
}

async function confirmQr() {
  if (!qrSession.value) return
  try {
    const acc = await api.confirmQrLogin(
      qrSession.value.session_id,
      qrCookieRaw.value,
      qrAccountName.value.trim() || undefined,
    )
    qrModalOpen.value = false
    qrCookieRaw.value = ''
    formAccountId.value = acc.id
    store.notify(`已本地保存 ${acc.account_name} 会话！`, 'success')
    await refreshAll()
  } catch (e) {
    store.notify(String(e), 'error')
  }
}

function openDouyinOAuth() {
  if (!douyinOauth.value) return
  if (!douyinOauth.value.configured) {
    store.notify('请先在「系统设置」填入抖音开放平台 Client Key 与 Client Secret 再发起 OAuth 授权', 'info')
    router.push('/settings')
    return
  }
  window.open(douyinOauth.value.oauth_url, '_blank', 'noopener,noreferrer')
}

async function checkAcc(id: string) {
  try {
    const acc = await api.checkAccount(id)
    store.notify(`账号 ${acc.account_name} 状态：${acc.status}`, acc.status === 'connected' ? 'success' : 'info')
    await refreshAll()
  } catch (e) {
    store.notify(`检测失败: ${e}`, 'error')
  }
}

async function deleteAcc(id: string) {
  try {
    await api.deleteAccount(id)
    if (formAccountId.value === id) formAccountId.value = ''
    await refreshAll()
  } catch (e) {
    store.notify(`删除失败: ${e}`, 'error')
  }
}

async function submitPublish(publishNow: boolean) {
  if (!formTitle.value.trim()) {
    store.notify('请填写发布标题', 'error')
    return
  }
  publishing.value = true
  try {
    const tags = formTags.value
      .split(/[\s,，]+/)
      .map((t) => t.trim())
      .filter(Boolean)
    await api.createPublishTask({
      media_id: formMediaId.value,
      clip_id: formClipId.value,
      account_id: formAccountId.value,
      platform: formPlatform.value,
      channel_mode: formChannel.value,
      title: formTitle.value.trim(),
      description: formDesc.value.trim(),
      tags,
      scheduled_at: !publishNow && formScheduledAt.value ? new Date(formScheduledAt.value).toISOString() : null,
      publish_now: publishNow,
    })
    store.notify(publishNow ? '发布任务已触发执行！' : '已加入本地定时发布队列！', 'success')
    await refreshAll()
    store.refreshOverview()
  } catch (e) {
    store.notify(`创建任务失败: ${e}`, 'error')
  } finally {
    publishing.value = false
  }
}

async function triggerNow(taskId: string) {
  try {
    await api.runPublishTaskNow(taskId)
    store.notify('发布任务已执行完成', 'success')
    await refreshAll()
  } catch (e) {
    store.notify(`发布失败: ${e}`, 'error')
  }
}

async function removeTask(taskId: string) {
  try {
    await api.deletePublishTask(taskId)
    await refreshAll()
  } catch (e) {
    store.notify(`删除失败: ${e}`, 'error')
  }
}
</script>

<template>
  <div class="space-y-6">
    <!-- Top Header & Dual-Channel Account Bind -->
    <section class="glass-panel p-6 space-y-4">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 class="text-xl font-bold text-white">多平台分发中心（三通道合规架构）</h1>
          <p class="text-xs text-slate-400 mt-1">
            支持「官方抖音 CLI（个人号零风控直发）」+「官方抖音 OpenAPI v2（企业号/蓝V）」+「本地自动化（小红书/B站/快手/视频号/TikTok）」。
          </p>
        </div>
        <div class="flex flex-wrap gap-2.5">
          <button class="btn-primary text-xs" @click="openQrLogin">
            <QrCode class="w-4 h-4" />
            网页扫码绑定账号
          </button>
          <button
            v-if="douyinOauth"
            class="btn-secondary text-xs"
            @click="openDouyinOAuth"
          >
            <ShieldCheck class="w-4 h-4 text-emerald-400" />
            官方抖音 OpenAPI OAuth 授权
            <ExternalLink class="w-3 h-3" />
          </button>
        </div>
      </div>

      <!-- Bound Accounts List -->
      <div v-if="accounts.length === 0" class="p-4 rounded-xl bg-canvas/70 border border-dashed border-border text-xs text-slate-400 text-center">
        暂无已绑定账号。点击右上角「网页扫码绑定账号」或完成官方抖音 OpenAPI OAuth 授权。
      </div>
      <div v-else class="grid grid-cols-1 md:grid-cols-3 gap-3">
        <div v-for="acc in accounts" :key="acc.id" class="glass-card p-3.5 space-y-2">
          <div class="flex items-start justify-between gap-2">
            <div>
              <div class="font-semibold text-sm text-white">{{ acc.account_name }}</div>
              <div class="text-[11px] font-mono text-slate-400">{{ acc.platform }} · {{ acc.channel_mode }}</div>
            </div>
            <StatusBadge :status="acc.status" />
          </div>
          <div class="flex items-center justify-between pt-2 border-t border-border/50">
            <button class="text-xs text-cyan-400 hover:underline flex items-center gap-1" @click="checkAcc(acc.id)">
              <RefreshCw class="w-3 h-3" />
              检测会话
            </button>
            <button class="btn-danger !p-1" @click="deleteAcc(acc.id)">
              <Trash2 class="w-3 h-3" />
            </button>
          </div>
        </div>
      </div>
    </section>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <!-- Create Publish Task -->
      <section class="glass-panel p-5 lg:col-span-5 space-y-4">
        <h2 class="font-semibold text-white">新建定时 / 立即发布任务</h2>

        <div class="space-y-3">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="text-xs text-slate-400 block mb-1">目标平台</label>
              <select v-model="formPlatform" class="input-field">
                <option v-for="p in platformOptions" :key="p.id" :value="p.id">{{ p.label }}</option>
              </select>
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">发送通道</label>
              <select v-model="formChannel" class="input-field">
                <option value="douyin_cli">官方抖音 CLI (个人号推荐 · 新开放)</option>
                <option value="oauth_openapi">官方抖音 OpenAPI v2 (企业号/蓝V)</option>
                <option value="local_browser">本地自动化 (Playwright · 6大平台)</option>
              </select>
            </div>
          </div>

          <div>
            <label class="text-xs text-slate-400 block mb-1">绑定账号（可选）</label>
            <select v-model="formAccountId" class="input-field">
              <option value="">默认 / Dry-Run 校验模式</option>
              <option v-for="acc in accounts" :key="acc.id" :value="acc.id">
                {{ acc.account_name }} ({{ acc.platform }} / {{ acc.channel_mode }})
              </option>
            </select>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="text-xs text-slate-400 block mb-1">选择原视频素材</label>
              <select v-model="formMediaId" class="input-field">
                <option value="">不指定</option>
                <option v-for="m in assets" :key="m.id" :value="m.id">{{ m.title }}</option>
              </select>
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">或选择高光切片</label>
              <select v-model="formClipId" class="input-field">
                <option value="">使用原视频</option>
                <option v-for="c in clips" :key="c.id" :value="c.id">{{ c.title }}</option>
              </select>
            </div>
          </div>

          <div>
            <label class="text-xs text-slate-400 block mb-1">作品标题</label>
            <input v-model="formTitle" class="input-field" placeholder="填写高点击率标题..." />
          </div>

          <div>
            <label class="text-xs text-slate-400 block mb-1">正文文案 / 简介</label>
            <textarea v-model="formDesc" rows="2" class="input-field" placeholder="视频简介与引导互动文案..." />
          </div>

          <div>
            <label class="text-xs text-slate-400 block mb-1">话题标签（空格分隔）</label>
            <input v-model="formTags" class="input-field" />
          </div>

          <div>
            <label class="text-xs text-slate-400 block mb-1">定时发布时间（留空则仅排队或立即发布）</label>
            <input v-model="formScheduledAt" type="datetime-local" class="input-field" />
          </div>

          <div class="flex gap-2.5 pt-2">
            <button class="btn-primary flex-1" :disabled="publishing" @click="submitPublish(true)">
              <Send class="w-4 h-4" />
              立即分发
            </button>
            <button class="btn-secondary flex-1" :disabled="publishing" @click="submitPublish(false)">
              加入定时排期
            </button>
          </div>
        </div>
      </section>

      <!-- Publish Schedule & Logs -->
      <section class="glass-panel p-5 lg:col-span-7 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="font-semibold text-white">分发排期与执行日志（{{ tasks.length }}）</h2>
          <button class="text-xs text-cyan-400 hover:underline" @click="refreshAll">刷新</button>
        </div>

        <div v-if="tasks.length === 0" class="py-16 text-center text-xs text-slate-500">
          暂无发布排期。在左侧填写标题并点击「立即分发」或「加入定时排期」。
        </div>

        <div v-else class="space-y-3">
          <div v-for="task in tasks" :key="task.id" class="glass-card p-4 space-y-2.5">
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <div class="flex items-center gap-2">
                  <span class="px-2 py-0.5 rounded bg-violet-500/20 text-violet-200 text-[10px] font-semibold uppercase">
                    {{ task.platform }}
                  </span>
                  <span class="text-[11px] font-mono text-slate-400">{{ task.channel_mode }}</span>
                </div>
                <h3 class="font-semibold text-sm text-white mt-1">{{ task.title }}</h3>
              </div>
              <StatusBadge :status="task.status" />
            </div>

            <div class="flex flex-wrap gap-1">
              <span v-for="tg in task.tags" :key="tg" class="text-[11px] text-cyan-300 bg-cyan-500/10 px-2 py-0.5 rounded">
                {{ tg }}
              </span>
            </div>

            <div v-if="task.result_log" class="p-2.5 rounded-lg bg-canvas/85 border border-border/60 text-[11px] text-slate-300 leading-relaxed">
              {{ task.result_log }}
            </div>

            <div class="flex items-center justify-between pt-2 border-t border-border/50 text-xs">
              <span class="text-slate-500 font-mono">
                {{ task.scheduled_at ? `排期: ${new Date(task.scheduled_at).toLocaleString()}` : task.id }}
              </span>
              <div class="flex items-center gap-2">
                <button
                  v-if="task.status === 'scheduled'"
                  class="btn-secondary !py-1 !px-2.5 text-xs"
                  @click="triggerNow(task.id)"
                >
                  <Play class="w-3 h-3 text-emerald-400" />
                  立即执行
                </button>
                <button class="btn-danger !p-1" @click="removeTask(task.id)">
                  <Trash2 class="w-3 h-3" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- Web QR Login Modal -->
    <div
      v-if="qrModalOpen"
      class="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
      @click.self="qrModalOpen = false"
    >
      <div class="glass-panel w-full max-w-md p-6 space-y-4">
        <div class="flex items-center justify-between">
          <h3 class="font-semibold text-white">本地网页扫码登录（Cookie 仅存本机）</h3>
          <button class="p-1 rounded-lg hover:bg-slate-800 text-slate-400" @click="qrModalOpen = false">
            <X class="w-4 h-4" />
          </button>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <select v-model="qrPlatform" class="input-field" @change="generateQr">
            <option v-for="p in platformOptions" :key="p.id" :value="p.id">{{ p.label }}</option>
          </select>
          <input v-model="qrAccountName" class="input-field" placeholder="账号备注名" />
        </div>

        <div class="p-4 rounded-2xl bg-canvas border border-border flex flex-col items-center gap-3 text-center">
          <img
            v-if="qrSession?.qr_image"
            :src="qrSession.qr_image"
            alt="Login QR Code"
            class="w-44 h-44 rounded-xl bg-white p-2"
          />
          <div v-else class="w-44 h-44 flex items-center justify-center text-xs text-slate-400">
            {{ qrLoading ? '生成二维码中...' : '等待生成' }}
          </div>
          <p class="text-xs text-slate-400 leading-relaxed">{{ qrSession?.instructions }}</p>
        </div>

        <div>
          <label class="text-xs text-slate-400 block mb-1">可选：粘贴浏览器 Cookie 字符串（仅存本地 data/sessions）</label>
          <input v-model="qrCookieRaw" class="input-field font-mono text-xs" placeholder="sessionid=...; ttwid=...（可留空体验绑定）" />
        </div>

        <button class="btn-primary w-full" @click="confirmQr">
          <CheckCircle2 class="w-4 h-4" />
          确认登录并保存到本地会话
        </button>
      </div>
    </div>
  </div>
</template>
