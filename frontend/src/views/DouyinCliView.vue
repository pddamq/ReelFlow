<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileText,
  History,
  LogOut,
  MessageSquare,
  QrCode,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Terminal,
  UserCircle2,
  Video,
  X,
} from 'lucide-vue-next'
import { api } from '@/api/client'
import StatusBadge from '@/components/StatusBadge.vue'
import { useAppStore } from '@/stores/app'
import type { DouyinCliStatus } from '@/types'
import { copyToClipboard } from '@/utils/clipboard'

const router = useRouter()
const store = useAppStore()

const status = ref<DouyinCliStatus | null>(null)
const loadingStatus = ref(false)
const installing = ref(false)
const activeTab = ref<'text' | 'videos' | 'history' | 'avatar'>('text')
const copiedCmd = ref('')

// Official QR Modal
const qrOpen = ref(false)
const qrImage = ref('')
const qrNote = ref('')
const qrBusy = ref(false)
const qrPolling = ref(false)

// Video text extraction
const textTarget = ref('')
const textCustomTitle = ref('')
const importToStudio = ref(true)
const extracting = ref(false)
const textResult = ref<{
  ok: boolean
  text: string
  imported_media_id: string
  stderr?: string
  data: unknown
} | null>(null)

// Videos & Comments
const videosOutput = ref('')
const loadingVideos = ref(false)
const commentItemId = ref('')
const commentsOutput = ref('')
const replyCommentId = ref('')
const replyContent = ref('')
const replyOutput = ref('')
const sendingReply = ref(false)

// History & Avatar
const historyKind = ref('video')
const historyOutput = ref('')
const avatarOutput = ref('')

async function refreshStatus() {
  loadingStatus.value = true
  try {
    status.value = await api.getDouyinCliStatus()
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    loadingStatus.value = false
  }
}

onMounted(refreshStatus)

async function handleInstall() {
  installing.value = true
  try {
    const res = await api.installDouyinCli()
    if (res.ok) {
      store.notify(`官方 douyin-open-cli 安装成功！路径：${res.binary_path}`, 'success')
      await refreshStatus()
      store.refreshOverview()
    } else {
      store.notify(`安装失败：${res.error || res.stderr || '请手动复制下方官方命令执行'}`, 'error')
    }
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    installing.value = false
  }
}

async function openOfficialQr() {
  qrOpen.value = true
  qrImage.value = ''
  qrNote.value = '正在调用 douyin-open-cli auth login --begin 生成官方二维码...'
  qrBusy.value = true
  try {
    const res = await api.beginDouyinCliLogin()
    qrImage.value = res.qr_image || ''
    qrNote.value = res.ok
      ? res.validity_note
      : res.stderr || '请先安装官方 douyin-open-cli 再发起扫码登录'
  } catch (e) {
    qrNote.value = String(e)
  } finally {
    qrBusy.value = false
  }
}

async function confirmOfficialQr() {
  qrPolling.value = true
  try {
    const res = await api.completeDouyinCliLogin()
    if (res.ok && res.login_status !== 'pending' && res.login_status !== 'waiting') {
      qrOpen.value = false
      store.notify('抖音官方 CLI 扫码授权成功！已同步到多平台分发中心（有效期 1 天）', 'success')
      await refreshStatus()
      store.refreshOverview()
    } else if (res.login_status === 'pending' || res.login_status === 'waiting') {
      store.notify(`等待手机抖音 App 确认授权中（建议 ${res.retry_after_seconds || 3} 秒后再点确认）`, 'info')
    } else {
      store.notify(res.stderr || '授权尚未完成或已过期', 'error')
    }
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    qrPolling.value = false
  }
}

async function handleLogout() {
  await api.logoutDouyinCli()
  store.notify('已退出官方抖音 CLI 本地授权', 'info')
  await refreshStatus()
}

async function handleExtractText() {
  if (!textTarget.value.trim()) return
  extracting.value = true
  try {
    const res = await api.extractDouyinCliText(
      textTarget.value.trim(),
      importToStudio.value,
      textCustomTitle.value.trim(),
    )
    textResult.value = res
    if (res.ok) {
      store.notify('官方逐字稿提取成功！', 'success')
      store.refreshOverview()
    } else {
      store.notify(res.stderr || '提取失败，请确认已安装并扫码登录 douyin-open-cli', 'error')
    }
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    extracting.value = false
  }
}

async function loadVideos() {
  loadingVideos.value = true
  try {
    const res = await api.listDouyinCliVideos(10)
    videosOutput.value = JSON.stringify(res.ok ? res.data : res, null, 2)
  } catch (e) {
    videosOutput.value = String(e)
  } finally {
    loadingVideos.value = false
  }
}

async function loadComments() {
  if (!commentItemId.value.trim()) return
  try {
    const res = await api.listDouyinCliComments(commentItemId.value.trim(), 20)
    commentsOutput.value = JSON.stringify(res.ok ? res.data : res, null, 2)
  } catch (e) {
    commentsOutput.value = String(e)
  }
}

async function sendReply(liveConfirm: boolean) {
  if (!commentItemId.value.trim() || !replyContent.value.trim()) {
    store.notify('请填写作品 ID 和评论内容', 'error')
    return
  }
  sendingReply.value = true
  try {
    const res = await api.replyDouyinCliComment({
      item_id: commentItemId.value.trim(),
      comment_id: replyCommentId.value.trim(),
      content: replyContent.value.trim(),
      dry_run: !liveConfirm,
      confirm: liveConfirm,
    })
    replyOutput.value = JSON.stringify(res, null, 2)
    store.notify(liveConfirm ? '已通过 --yes 正式发送评论' : '已完成 --dry-run 安全预检（未实际发送）', 'info')
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    sendingReply.value = false
  }
}

async function loadHistory() {
  const res = await api.getDouyinCliHistory(historyKind.value, 20)
  historyOutput.value = JSON.stringify(res.ok ? res.data : res, null, 2)
}

async function loadAvatar() {
  const res = await api.getDouyinCliAvatar()
  avatarOutput.value = JSON.stringify(res.ok ? res.data : res, null, 2)
}

async function copyInstallCmd(text: string, key: string) {
  await copyToClipboard(text)
  copiedCmd.value = key
  store.notify('官方安装命令已复制到剪贴板', 'success')
  window.setTimeout(() => (copiedCmd.value = ''), 1800)
}
</script>

<template>
  <div class="space-y-6">
    <!-- Top Hero Card -->
    <section class="glass-panel p-6 relative overflow-hidden space-y-5">
      <div class="absolute -right-12 -top-12 w-64 h-64 rounded-full bg-emerald-500/15 blur-3xl pointer-events-none" />
      <div class="relative flex flex-col lg:flex-row lg:items-center justify-between gap-5">
        <div class="space-y-2 max-w-2xl">
          <div class="flex flex-wrap items-center gap-2">
            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/35">
              <Terminal class="w-3.5 h-3.5" />
              2026.12 抖音官方开放 · douyin-open-cli 原生伴侣
            </span>
            <StatusBadge :status="status?.installed ? (status?.authenticated ? 'connected' : 'ready') : 'disconnected'" />
          </div>
          <h1 class="text-2xl font-bold text-white">官方抖音 CLI 可视化伴侣中心（个人号零风控通道）</h1>
          <p class="text-xs text-slate-300 leading-relaxed">
            无需企业营业执照，也不依赖脆弱爬虫：直接调用抖音官方开源 CLI（`douyin-open-cli`），实现手机抖音 App 扫码授权（1天有效）、官方秒提视频逐字稿、作品数据与评论安全管理、浏览历史选题调研以及 AI 分身查看，全部写操作默认开启 `--dry-run` 防误发护栏。
          </p>
        </div>

        <div class="flex flex-wrap gap-2.5 shrink-0">
          <button
            v-if="!status?.installed"
            class="btn-primary text-xs"
            :disabled="installing"
            @click="handleInstall"
          >
            <Download class="w-4 h-4" />
            {{ installing ? '正在拉取官方安装脚本...' : '一键安装官方 CLI' }}
          </button>
          <button class="btn-primary text-xs" @click="openOfficialQr">
            <QrCode class="w-4 h-4" />
            抖音 App 官方扫码登录
          </button>
          <button v-if="status?.authenticated" class="btn-secondary text-xs" @click="handleLogout">
            <LogOut class="w-3.5 h-3.5 text-rose-400" />
            退出授权
          </button>
          <button class="btn-secondary text-xs" :disabled="loadingStatus" @click="refreshStatus">
            <RefreshCw class="w-3.5 h-3.5" :class="loadingStatus ? 'animate-spin' : ''" />
            检测状态
          </button>
        </div>
      </div>

      <!-- Status Bar -->
      <div v-if="status" class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
        <div class="p-3 rounded-xl bg-canvas/80 border border-border/70">
          <div class="text-slate-400">二进制路径</div>
          <div class="font-mono text-slate-100 mt-1 truncate">
            {{ status.binary_path || '尚未安装（可点击右上角一键安装）' }}
          </div>
        </div>
        <div class="p-3 rounded-xl bg-canvas/80 border border-border/70">
          <div class="text-slate-400">CLI 版本 & 扫码状态</div>
          <div class="font-mono mt-1 flex items-center gap-2">
            <span class="text-cyan-300">{{ status.version || '未检测' }}</span>
            <span :class="status.authenticated ? 'text-emerald-400' : 'text-amber-300'">
              · {{ status.authenticated ? '已授权个人号' : '待扫码登录' }}
            </span>
          </div>
        </div>
        <div class="p-3 rounded-xl bg-canvas/80 border border-border/70">
          <div class="text-slate-400">写操作安全护栏</div>
          <div class="text-emerald-300 mt-1 flex items-center gap-1.5 font-medium">
            <ShieldCheck class="w-3.5 h-3.5" />
            {{ status.safe_mode ? '已开启（默认 --dry-run 预览，显式确认才发 --yes）' : '直发模式' }}
          </div>
        </div>
      </div>

      <!-- Install Guide Box when not installed -->
      <div v-if="status && !status.installed" class="p-4 rounded-xl bg-canvas/90 border border-amber-500/30 space-y-2.5">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold text-amber-300">尚未检测到 `douyin-open-cli` — 支持点击上方「一键安装」或手动执行官方命令</span>
          <a :href="status.install.guide_url" target="_blank" class="text-xs text-cyan-400 hover:underline">
            官方安装指南 ↗
          </a>
        </div>
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-3 text-[11px]">
          <div class="p-2.5 rounded-lg bg-panel border border-border/60 space-y-1.5">
            <div class="flex items-center justify-between text-slate-300 font-medium">
              <span>Windows PowerShell</span>
              <button class="text-cyan-400 flex items-center gap-1" @click="copyInstallCmd(status.install.windows_powershell, 'win')">
                <Check v-if="copiedCmd === 'win'" class="w-3 h-3" />
                <Copy v-else class="w-3 h-3" />
                复制
              </button>
            </div>
            <pre class="font-mono text-slate-400 overflow-x-auto whitespace-pre-wrap break-all">{{ status.install.windows_powershell }}</pre>
          </div>
          <div class="p-2.5 rounded-lg bg-panel border border-border/60 space-y-1.5">
            <div class="flex items-center justify-between text-slate-300 font-medium">
              <span>macOS / Linux</span>
              <button class="text-cyan-400 flex items-center gap-1" @click="copyInstallCmd(status.install.macos_linux_sh, 'unix')">
                <Check v-if="copiedCmd === 'unix'" class="w-3 h-3" />
                <Copy v-else class="w-3 h-3" />
                复制
              </button>
            </div>
            <pre class="font-mono text-slate-400 overflow-x-auto whitespace-pre-wrap break-all">{{ status.install.macos_linux_sh }}</pre>
          </div>
        </div>
      </div>
    </section>

    <!-- Feature Tabs -->
    <div class="flex flex-wrap gap-2">
      <button
        v-for="tab in [
          { id: 'text', label: '官方秒提逐字稿 → AI 拆解', icon: FileText },
          { id: 'videos', label: '作品列表 & 评论安全管理', icon: Video },
          { id: 'history', label: '观看/搜索历史（选题调研）', icon: History },
          { id: 'avatar', label: 'AI 分身 & 兴趣卡', icon: UserCircle2 },
        ] as const"
        :key="tab.id"
        class="px-4 py-2 rounded-xl text-xs font-medium inline-flex items-center gap-2 border transition"
        :class="
          activeTab === tab.id
            ? 'bg-violet-600/25 border-violet-500 text-white'
            : 'bg-panel border-border text-slate-400 hover:text-white'
        "
        @click="activeTab = tab.id"
      >
        <component :is="tab.icon" class="w-3.5 h-3.5" />
        {{ tab.label }}
      </button>
    </div>

    <!-- Tab 1: Official Video Text -> AI Viral Lab -->
    <section v-if="activeTab === 'text'" class="glass-panel p-6 space-y-4">
      <div>
        <h2 class="font-semibold text-white">官方 `video text` 秒提逐字稿（免下载、免本地 GPU）</h2>
        <p class="text-xs text-slate-400 mt-1">
          直接调用抖音官方 `douyin-open-cli video text` 获取高精度口播文案，勾选「自动导入素材库」后可一键跳入 AI 爆款拆解工作室生成 3 套同款二创脚本。
        </p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-12 gap-3">
        <input
          v-model="textTarget"
          class="input-field md:col-span-6"
          placeholder="输入抖音视频链接或 aweme_id..."
        />
        <input
          v-model="textCustomTitle"
          class="input-field md:col-span-3"
          placeholder="自定义标题（可选）"
        />
        <button class="btn-primary md:col-span-3" :disabled="extracting || !textTarget.trim()" @click="handleExtractText">
          <FileText class="w-4 h-4" />
          {{ extracting ? '官方提取中...' : '提取官方逐字稿' }}
        </button>
      </div>

      <label class="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
        <input v-model="importToStudio" type="checkbox" class="accent-violet-500" />
        提取成功后自动写入本地素材库并生成 SRT 字幕，直接送入 AI 爆款拆解
      </label>

      <div v-if="textResult" class="p-4 rounded-xl bg-canvas border border-border space-y-3">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold" :class="textResult.ok ? 'text-emerald-300' : 'text-rose-300'">
            {{ textResult.ok ? '提取成功' : '执行提示' }}
          </span>
          <button
            v-if="textResult.imported_media_id"
            class="btn-primary !py-1.5 !px-3 text-xs"
            @click="router.push({ path: '/ai', query: { media_id: textResult.imported_media_id } })"
          >
            <Sparkles class="w-3.5 h-3.5" />
            立即去 AI 爆款拆解 →
          </button>
        </div>
        <pre class="text-xs text-slate-200 whitespace-pre-wrap font-sans leading-relaxed">{{ textResult.text || textResult.stderr || JSON.stringify(textResult.data, null, 2) }}</pre>
      </div>
    </section>

    <!-- Tab 2: Personal Videos & Safe Comment Reply -->
    <section v-if="activeTab === 'videos'" class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="glass-panel p-5 space-y-3">
        <div class="flex items-center justify-between">
          <h2 class="font-semibold text-sm text-white">个人号已发布作品 (`video list`)</h2>
          <button class="btn-secondary !py-1.5 !px-3 text-xs" :disabled="loadingVideos" @click="loadVideos">
            <RefreshCw class="w-3.5 h-3.5" :class="loadingVideos ? 'animate-spin' : ''" />
            拉取最新 10 条
          </button>
        </div>
        <pre class="min-h-[260px] max-h-[380px] p-3.5 rounded-xl bg-canvas border border-border/70 font-mono text-xs text-cyan-300 overflow-auto">{{ videosOutput || '// 点击右上角「拉取最新 10 条」查看个人号作品 JSON 数据' }}</pre>
      </div>

      <div class="glass-panel p-5 space-y-3">
        <h2 class="font-semibold text-sm text-white flex items-center gap-2">
          <MessageSquare class="w-4 h-4 text-violet-400" />
          评论读取与双保险安全回复 (`comment list / reply`)
        </h2>
        <div class="flex gap-2">
          <input v-model="commentItemId" class="input-field" placeholder="输入作品 item_id / aweme_id" />
          <button class="btn-secondary shrink-0 text-xs" @click="loadComments">拉取评论</button>
        </div>
        <input v-model="replyCommentId" class="input-field text-xs" placeholder="回复指定 comment_id（留空则为一级评论）" />
        <textarea v-model="replyContent" rows="2" class="input-field text-xs" placeholder="输入回复文案..." />
        <div class="flex gap-2">
          <button class="btn-secondary flex-1 text-xs" :disabled="sendingReply" @click="sendReply(false)">
            <ShieldCheck class="w-3.5 h-3.5 text-emerald-400" />
            安全预检 (--dry-run)
          </button>
          <button class="btn-primary flex-1 text-xs" :disabled="sendingReply" @click="sendReply(true)">
            确认实发 (--yes)
          </button>
        </div>
        <pre class="max-h-44 p-3 rounded-xl bg-canvas border border-border/70 font-mono text-[11px] text-emerald-300 overflow-auto">{{ replyOutput || commentsOutput || '// 写操作默认走 --dry-run 预览，防止误操作' }}</pre>
      </div>
    </section>

    <!-- Tab 3: History -->
    <section v-if="activeTab === 'history'" class="glass-panel p-6 space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="font-semibold text-white">个人浏览与搜索历史（AI 选题调研库）</h2>
          <p class="text-xs text-slate-400 mt-0.5">调用 `douyin-open-cli history &lt;video|live|comment|search&gt;` 快速回顾你最近看过的爆款与热搜词。</p>
        </div>
        <div class="flex gap-2">
          <select v-model="historyKind" class="input-field !w-36">
            <option value="video">视频历史</option>
            <option value="live">直播历史</option>
            <option value="comment">评论历史</option>
            <option value="search">搜索历史</option>
          </select>
          <button class="btn-primary text-xs" @click="loadHistory">拉取记录</button>
        </div>
      </div>
      <pre class="min-h-[240px] max-h-[420px] p-4 rounded-xl bg-canvas border border-border/70 font-mono text-xs text-cyan-300 overflow-auto">{{ historyOutput || '// 选择类别后点击「拉取记录」' }}</pre>
    </section>

    <!-- Tab 4: AI Avatar -->
    <section v-if="activeTab === 'avatar'" class="glass-panel p-6 space-y-4">
      <div class="flex items-center justify-between">
        <div>
          <h2 class="font-semibold text-white">抖音官方 AI 分身 & 兴趣卡 CLI</h2>
          <p class="text-xs text-slate-400 mt-0.5">读取你在抖音创建的 AI 分身人设与音色配置（`avatar profile get`）。</p>
        </div>
        <button class="btn-primary text-xs" @click="loadAvatar">查询 AI 分身配置</button>
      </div>
      <pre class="min-h-[200px] p-4 rounded-xl bg-canvas border border-border/70 font-mono text-xs text-violet-300 overflow-auto">{{ avatarOutput || '// 点击右上角查询当前账号绑定的抖音 AI 分身人设' }}</pre>
    </section>

    <!-- Official QR Login Modal -->
    <div
      v-if="qrOpen"
      class="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
      @click.self="qrOpen = false"
    >
      <div class="glass-panel w-full max-w-md p-6 space-y-4">
        <div class="flex items-center justify-between">
          <h3 class="font-semibold text-white">抖音官方 CLI 非阻塞扫码授权</h3>
          <button class="p-1 rounded-lg hover:bg-slate-800 text-slate-400" @click="qrOpen = false">
            <X class="w-4 h-4" />
          </button>
        </div>

        <div class="p-4 rounded-2xl bg-canvas border border-border flex flex-col items-center gap-3 text-center">
          <img
            v-if="qrImage"
            :src="qrImage"
            alt="Official Douyin CLI QR"
            class="w-48 h-48 rounded-xl bg-white p-2"
          />
          <div v-else class="w-48 h-48 flex items-center justify-center text-xs text-slate-400 px-3">
            {{ qrBusy ? '正在调用官方 CLI 生成二维码...' : '未获取到二维码 PNG' }}
          </div>
          <p class="text-xs text-slate-300 leading-relaxed">{{ qrNote }}</p>
        </div>

        <button class="btn-primary w-full" :disabled="qrPolling || !qrImage" @click="confirmOfficialQr">
          <CheckCircle2 class="w-4 h-4" />
          {{ qrPolling ? '正在校验授权状态...' : '我已在手机抖音 App 扫码确认' }}
        </button>
      </div>
    </div>
  </div>
</template>
