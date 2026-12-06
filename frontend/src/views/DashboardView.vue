<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Bot,
  CheckCircle2,
  Cpu,
  Film,
  Play,
  Radio,
  Scissors,
  Send,
  Sparkles,
  Wand2,
  XCircle,
} from 'lucide-vue-next'
import { api } from '@/api/client'
import StatusBadge from '@/components/StatusBadge.vue'
import { useAppStore } from '@/stores/app'

const router = useRouter()
const store = useAppStore()
const demoLoading = ref(false)

onMounted(() => {
  store.refreshOverview()
})

async function runQuickDemoFlow() {
  demoLoading.value = true
  try {
    const asset = await api.createDemoMedia('抖音AI工作流爆款拆解演示', 12)
    await api.runFullPipeline(asset.id, {
      target_niche: 'AI效率工具',
      tone: '干货犀利',
      auto_clip: true,
      vertical_clip: true,
    })
    store.drawerOpen = true
    store.notify('已用 FFmpeg 生成演示视频并启动「转写 → AI爆款拆解 → 9:16高光切片」全链路！', 'success')
    await store.refreshOverview()
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    demoLoading.value = false
  }
}

const kpis = [
  { key: 'media_assets', label: '本地视频素材', icon: Film, accent: 'from-violet-500 to-indigo-500', to: '/studio' },
  { key: 'ai_analyses', label: 'AI 爆款拆解报告', icon: Sparkles, accent: 'from-cyan-500 to-blue-500', to: '/ai' },
  { key: 'highlight_clips', label: 'FFmpeg 高光切片', icon: Scissors, accent: 'from-fuchsia-500 to-pink-500', to: '/live' },
  { key: 'publish_tasks', label: '多平台分发任务', icon: Send, accent: 'from-emerald-500 to-teal-500', to: '/publish' },
] as const
</script>

<template>
  <div class="space-y-6">
    <!-- Hero Banner -->
    <section class="glass-panel p-6 md:p-8 relative overflow-hidden">
      <div class="absolute -right-16 -top-16 w-72 h-72 rounded-full bg-violet-600/15 blur-3xl pointer-events-none" />
      <div class="absolute right-24 -bottom-20 w-72 h-72 rounded-full bg-cyan-500/15 blur-3xl pointer-events-none" />

      <div class="relative flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div class="space-y-3 max-w-2xl">
          <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium bg-cyan-500/10 text-cyan-300 border border-cyan-500/30">
            <Cpu class="w-3.5 h-3.5" />
            本地优先 · 零服务器费用 · Apache-2.0 宽松开源协议
          </div>
          <h1 class="text-2xl md:text-3xl font-bold tracking-tight text-white">
            ReelFlow 本地 AI 短视频全链路工作台
          </h1>
          <p class="text-sm text-slate-300 leading-relaxed">
            一站式打通「抖音 / TikTok / B站 解析入库 → Whisper 字幕提取 → LLM 黄金3秒爆款拆解与脚本二创 → 直播录制与 9:16 高光切片 → 官方 OpenAPI / 本地扫码多平台定时发布」，并内置标准 MCP Server 供 Claude / Cursor 直接接管。
          </p>
        </div>

        <div class="flex flex-wrap gap-3 shrink-0">
          <button class="btn-primary !py-2.5 !px-5" :disabled="demoLoading" @click="runQuickDemoFlow">
            <Wand2 class="w-4 h-4" />
            {{ demoLoading ? '正在合成并运行流水线...' : '一键跑通全链路演示' }}
          </button>
          <button class="btn-secondary !py-2.5" @click="router.push('/mcp')">
            <Bot class="w-4 h-4 text-violet-400" />
            配置 MCP Agent
          </button>
        </div>
      </div>
    </section>

    <!-- KPI Cards -->
    <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div
        v-for="item in kpis"
        :key="item.key"
        class="glass-card p-5 cursor-pointer group"
        @click="router.push(item.to)"
      >
        <div class="flex items-center justify-between mb-3">
          <span class="text-xs font-medium text-slate-400">{{ item.label }}</span>
          <div
            class="w-9 h-9 rounded-xl bg-gradient-to-br flex items-center justify-center shadow-md"
            :class="item.accent"
          >
            <component :is="item.icon" class="w-4 h-4 text-white" />
          </div>
        </div>
        <div class="text-3xl font-bold text-white tracking-tight">
          {{ store.overview?.stats[item.key] ?? 0 }}
        </div>
        <div class="mt-2 text-xs text-slate-400 group-hover:text-cyan-300 transition">
          进入模块 →
        </div>
      </div>
    </section>

    <!-- Two Columns: Engine Health + Recent Jobs -->
    <div class="grid grid-cols-1 lg:grid-cols-5 gap-6">
      <!-- Local Engines Readiness -->
      <section class="glass-panel p-5 lg:col-span-2 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="font-semibold text-white">本地引擎就绪状态</h2>
          <button class="text-xs text-cyan-400 hover:underline" @click="router.push('/settings')">
            配置引擎
          </button>
        </div>

        <div v-if="store.overview" class="space-y-2.5 text-sm">
          <div
            v-for="row in [
              { name: '官方抖音 CLI (douyin-open-cli · 2026.12 新开放)', ok: store.overview.engines.douyin_cli_installed, hint: store.overview.engines.douyin_cli_installed ? '个人号官方零风控扫码、逐字稿与直发已就绪' : '点击右上角或侧边栏「官方抖音 CLI」一键安装' },
              { name: 'FFmpeg / FFprobe 音视频内核', ok: store.overview.engines.ffmpeg, hint: '已安装，支持实时转码与9:16切片' },
              { name: 'LLM 大模型接口', ok: store.overview.engines.llm_configured, hint: store.overview.engines.llm_configured ? `${store.overview.engines.llm_provider} / ${store.overview.engines.llm_model}` : '未填 Key（自动启用本地启发式拆解）' },
              { name: 'faster-whisper 本地离线转写', ok: store.overview.engines.faster_whisper_installed, hint: store.overview.engines.cuda_gpu ? '检测到 CUDA GPU 加速' : '可选安装 requirements-ai.txt' },
              { name: '官方抖音企业 OpenAPI v2', ok: store.overview.engines.douyin_openapi_configured, hint: '企业号/蓝V合规 OAuth2 通道' },
              { name: 'Playwright 本地跨平台发布', ok: store.overview.engines.playwright_installed, hint: '用于小红书 / B站 / 快手 / 视频号 / TikTok' },
            ]"
            :key="row.name"
            class="flex items-start justify-between gap-3 p-3 rounded-xl bg-canvas/70 border border-border/60"
          >
            <div class="min-w-0">
              <div class="text-slate-100 font-medium text-xs">{{ row.name }}</div>
              <div class="text-[11px] text-slate-400 mt-0.5 truncate">{{ row.hint }}</div>
            </div>
            <CheckCircle2 v-if="row.ok" class="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <XCircle v-else class="w-4 h-4 text-slate-500 shrink-0 mt-0.5" />
          </div>
        </div>
      </section>

      <!-- Recent Jobs -->
      <section class="glass-panel p-5 lg:col-span-3 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="font-semibold text-white">近期自动化任务流</h2>
          <button class="text-xs text-cyan-400 hover:underline" @click="store.drawerOpen = true">
            打开日志抽屉
          </button>
        </div>

        <div v-if="!store.jobs.length" class="py-14 text-center space-y-3">
          <Radio class="w-8 h-8 text-slate-600 mx-auto" />
          <p class="text-sm text-slate-400">尚未运行任务，点击上方「一键跑通全链路演示」立即体验真实 FFmpeg + AI 流水线。</p>
        </div>

        <div v-else class="space-y-2.5">
          <div
            v-for="job in store.jobs.slice(0, 6)"
            :key="job.id"
            class="p-3.5 rounded-xl bg-canvas/75 border border-border/60 flex items-center justify-between gap-4"
          >
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-2">
                <span class="text-sm font-medium text-slate-100 truncate">{{ job.title }}</span>
                <span class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                  {{ job.job_type }}
                </span>
              </div>
              <div class="text-xs text-slate-400 mt-1 truncate">{{ job.message }}</div>
            </div>
            <div class="flex items-center gap-3 shrink-0">
              <span class="text-xs font-mono text-slate-300">{{ job.progress }}%</span>
              <StatusBadge :status="job.status" />
            </div>
          </div>
        </div>

        <!-- Quick Shortcuts -->
        <div class="pt-2 border-t border-border/60 flex flex-wrap gap-2">
          <button class="btn-secondary text-xs" @click="router.push('/studio')">
            <Play class="w-3.5 h-3.5 text-cyan-400" />
            去解析抖音/TikTok链接
          </button>
          <button class="btn-secondary text-xs" @click="router.push('/live')">
            <Radio class="w-3.5 h-3.5 text-rose-400" />
            去配置直播录播切片
          </button>
          <button class="btn-secondary text-xs" @click="router.push('/publish')">
            <Send class="w-3.5 h-3.5 text-emerald-400" />
            去扫码绑定发布账号
          </button>
        </div>
      </section>
    </div>
  </div>
</template>
