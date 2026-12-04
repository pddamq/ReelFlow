<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Check,
  Copy,
  Download,
  FileAudio,
  Flame,
  Save,
  Send,
  Sparkles,
} from 'lucide-vue-next'
import { api } from '@/api/client'
import { useAppStore } from '@/stores/app'
import { copyToClipboard } from '@/utils/clipboard'
import type { AIAnalysis, MediaAsset, Transcript } from '@/types'

const route = useRoute()
const router = useRouter()
const store = useAppStore()

const assets = ref<MediaAsset[]>([])
const selectedMediaId = ref('')
const transcripts = ref<Transcript[]>([])
const analyses = ref<AIAnalysis[]>([])

const targetNiche = ref('AI科技与效率工具')
const tone = ref('干货犀利')
const language = ref('zh')
const transcribing = ref(false)
const analyzing = ref(false)
const savingSub = ref(false)
const copiedKey = ref('')

const selectedAsset = computed(() => assets.value.find((a) => a.id === selectedMediaId.value) || null)
const latestTranscript = computed(() => transcripts.value[0] || null)
const latestAnalysis = computed(() => analyses.value[0] || null)

async function loadMediaDetails(mediaId: string) {
  if (!mediaId) return
  const [trs, ans] = await Promise.all([api.listTranscripts(mediaId), api.listAnalyses(mediaId)])
  transcripts.value = trs
  analyses.value = ans
}

onMounted(async () => {
  assets.value = await api.listMedia()
  const qId = String(route.query.media_id || '')
  if (qId && assets.value.some((a) => a.id === qId)) {
    selectedMediaId.value = qId
  } else if (assets.value.length > 0) {
    selectedMediaId.value = assets.value[0].id
  }
})

watch(selectedMediaId, (id) => {
  if (id) loadMediaDetails(id)
})

async function handleTranscribe() {
  if (!selectedMediaId.value) return
  transcribing.value = true
  try {
    await api.transcribe(selectedMediaId.value, language.value)
    await loadMediaDetails(selectedMediaId.value)
    store.notify('语音提取与字幕时间轴生成完成', 'success')
  } catch (e) {
    store.notify(`转写失败: ${e}`, 'error')
  } finally {
    transcribing.value = false
  }
}

async function handleSaveTranscript() {
  if (!latestTranscript.value) return
  savingSub.value = true
  try {
    await api.updateTranscript(latestTranscript.value.id, latestTranscript.value.segments)
    await loadMediaDetails(selectedMediaId.value)
    store.notify('字幕修改已保存并同步更新 SRT', 'success')
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    savingSub.value = false
  }
}

async function handleAnalyze() {
  if (!selectedMediaId.value) return
  analyzing.value = true
  try {
    await api.analyzeViral({
      media_id: selectedMediaId.value,
      target_niche: targetNiche.value,
      tone: tone.value,
    })
    await loadMediaDetails(selectedMediaId.value)
    store.notify('AI 爆款拆解与 3 套二创脚本已生成', 'success')
  } catch (e) {
    store.notify(`拆解失败: ${e}`, 'error')
  } finally {
    analyzing.value = false
  }
}

async function copyText(text: string, key: string) {
  const ok = await copyToClipboard(text)
  if (!ok) {
    store.notify('复制失败，请手动选中复制', 'error')
    return
  }
  copiedKey.value = key
  store.notify('已复制到剪贴板', 'info')
  window.setTimeout(() => (copiedKey.value = ''), 1800)
}

function sendTitleToPublish(title: string) {
  router.push({
    path: '/publish',
    query: {
      media_id: selectedMediaId.value,
      title,
      tags: (latestAnalysis.value?.hashtags || []).join(','),
    },
  })
}

const scoreLabelMap: Record<string, string> = {
  hook: '前3秒钩子',
  pacing: '节奏密度',
  emotion: '情绪张力',
  value: '干货价值',
  cta: '互动转化',
}
</script>

<template>
  <div class="space-y-6">
    <!-- Top Controls -->
    <section class="glass-panel p-5 flex flex-col lg:flex-row lg:items-end gap-4">
      <div class="flex-1 space-y-1.5">
        <label class="text-xs text-slate-400 font-medium">选择要拆解的视频素材</label>
        <select v-model="selectedMediaId" class="input-field">
          <option v-if="assets.length === 0" value="">请先在「素材解析库」导入或生成演示视频</option>
          <option v-for="a in assets" :key="a.id" :value="a.id">
            [{{ a.platform }}] {{ a.title }} ({{ a.duration.toFixed(1) }}s)
          </option>
        </select>
      </div>

      <div class="w-full lg:w-44 space-y-1.5">
        <label class="text-xs text-slate-400 font-medium">二创目标赛道</label>
        <input v-model="targetNiche" class="input-field" placeholder="如：AI工具 / 职场" />
      </div>

      <div class="w-full lg:w-36 space-y-1.5">
        <label class="text-xs text-slate-400 font-medium">脚本风格</label>
        <input v-model="tone" class="input-field" placeholder="干货犀利" />
      </div>

      <div class="flex gap-2 shrink-0">
        <button class="btn-secondary" :disabled="!selectedMediaId || transcribing" @click="handleTranscribe">
          <FileAudio class="w-4 h-4 text-cyan-400" />
          {{ transcribing ? '提取中...' : '提取字幕' }}
        </button>
        <button class="btn-primary" :disabled="!selectedMediaId || analyzing" @click="handleAnalyze">
          <Sparkles class="w-4 h-4" />
          {{ analyzing ? 'AI 拆解中...' : 'AI 爆款拆解' }}
        </button>
      </div>
    </section>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <!-- Left: Video & Editable Transcript Timeline -->
      <section class="lg:col-span-5 space-y-5">
        <div class="glass-panel overflow-hidden">
          <div class="p-3.5 border-b border-border flex items-center justify-between">
            <span class="text-xs font-semibold text-slate-200">视频预览</span>
            <span v-if="selectedAsset" class="text-[11px] font-mono text-slate-400">
              {{ selectedAsset.width }}x{{ selectedAsset.height }} · {{ selectedAsset.duration.toFixed(1) }}s
            </span>
          </div>
          <div class="bg-black aspect-video flex items-center justify-center">
            <video
              v-if="selectedAsset?.video_url"
              :src="selectedAsset.video_url"
              controls
              class="w-full h-full"
            />
            <span v-else class="text-xs text-slate-500">选择带本地视频文件的素材以预览</span>
          </div>
        </div>

        <!-- Transcript Editor -->
        <div class="glass-panel p-5 space-y-4">
          <div class="flex items-center justify-between gap-2">
            <div>
              <h2 class="font-semibold text-sm text-white">时间轴字幕编辑器</h2>
              <p v-if="latestTranscript" class="text-[11px] text-slate-400 font-mono mt-0.5">
                {{ latestTranscript.engine }} · {{ latestTranscript.model_name }}
              </p>
            </div>
            <div v-if="latestTranscript" class="flex items-center gap-1.5">
              <button class="btn-secondary !py-1 !px-2.5 text-xs" :disabled="savingSub" @click="handleSaveTranscript">
                <Save class="w-3.5 h-3.5 text-emerald-400" />
                保存
              </button>
              <a
                :href="`/api/v1/ai/transcript/${latestTranscript.id}/export/srt`"
                class="btn-secondary !py-1 !px-2.5 text-xs"
              >
                <Download class="w-3.5 h-3.5 text-cyan-400" />
                SRT
              </a>
              <a
                :href="`/api/v1/ai/transcript/${latestTranscript.id}/export/vtt`"
                class="btn-secondary !py-1 !px-2.5 text-xs"
              >
                VTT
              </a>
            </div>
          </div>

          <div v-if="!latestTranscript" class="py-10 text-center text-xs text-slate-500">
            点击上方「提取字幕」调用 FFmpeg + Whisper 生成带时间戳逐字稿。
          </div>

          <div v-else class="space-y-2.5 max-h-[420px] overflow-y-auto pr-1">
            <div
              v-for="(seg, idx) in latestTranscript.segments"
              :key="idx"
              class="p-2.5 rounded-xl bg-canvas/80 border border-border/70 space-y-1.5"
            >
              <div class="flex items-center justify-between text-[11px] font-mono text-cyan-400">
                <span>#{{ idx + 1 }}</span>
                <span>{{ seg.start.toFixed(2) }}s → {{ seg.end.toFixed(2) }}s</span>
              </div>
              <textarea
                v-model="seg.text"
                rows="2"
                class="w-full bg-transparent text-xs text-slate-100 focus:outline-none resize-none leading-relaxed"
              />
            </div>
          </div>
        </div>
      </section>

      <!-- Right: AI Viral Deconstruction & Script Rewrites -->
      <section class="lg:col-span-7 space-y-5">
        <div v-if="!latestAnalysis" class="glass-panel p-14 text-center space-y-3">
          <Sparkles class="w-10 h-10 text-violet-500/60 mx-auto" />
          <h3 class="text-slate-200 font-medium">等待 AI 爆款结构拆解</h3>
          <p class="text-xs text-slate-400 max-w-md mx-auto">
            点击右上角「AI 爆款拆解」，自动分析黄金前 3 秒钩子、五维爆款得分、分镜节奏并输出 3 套可直接开拍的同款口播二创脚本。
          </p>
        </div>

        <template v-else>
          <!-- Viral Score Card -->
          <div class="glass-panel p-5 space-y-4">
            <div class="flex items-start justify-between gap-4">
              <div class="space-y-1">
                <div class="flex items-center gap-2">
                  <Flame class="w-4 h-4 text-amber-400" />
                  <h2 class="font-semibold text-white">爆款结构综合诊断</h2>
                  <span class="text-[11px] font-mono px-2 py-0.5 rounded bg-violet-500/15 text-violet-300 border border-violet-500/30">
                    {{ latestAnalysis.provider }} · {{ latestAnalysis.model_name }}
                  </span>
                </div>
                <p class="text-xs text-slate-300 leading-relaxed">{{ latestAnalysis.summary }}</p>
              </div>
              <div class="text-center px-4 py-2 rounded-2xl bg-gradient-to-br from-violet-600/30 to-cyan-500/20 border border-violet-500/40 shrink-0">
                <div class="text-3xl font-black text-white">{{ latestAnalysis.viral_score }}</div>
                <div class="text-[10px] text-cyan-300 uppercase tracking-wider">Viral Score</div>
              </div>
            </div>

            <!-- Five Dimensions -->
            <div class="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
              <div
                v-for="(val, key) in latestAnalysis.scores"
                :key="key"
                class="p-2.5 rounded-xl bg-canvas/80 border border-border/60 space-y-1.5"
              >
                <div class="flex items-center justify-between text-[11px]">
                  <span class="text-slate-400">{{ scoreLabelMap[key] || key }}</span>
                  <span class="font-mono font-bold text-cyan-300">{{ val }}</span>
                </div>
                <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    class="h-full rounded-full bg-gradient-to-r from-violet-500 to-cyan-400"
                    :style="{ width: `${val}%` }"
                  />
                </div>
              </div>
            </div>

            <!-- Golden 3s -->
            <div class="p-4 rounded-xl bg-amber-500/5 border border-amber-500/25 space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-xs font-semibold text-amber-300">黄金前 3 秒深度拆解</span>
                <span class="text-[11px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-200">
                  {{ latestAnalysis.golden_3s.hook_type }}
                </span>
              </div>
              <div class="text-sm font-medium text-white">“{{ latestAnalysis.golden_3s.original_opening }}”</div>
              <p class="text-xs text-slate-300"><strong>吸睛机制：</strong>{{ latestAnalysis.golden_3s.why_it_works }}</p>
              <p class="text-xs text-cyan-300"><strong>优化建议：</strong>{{ latestAnalysis.golden_3s.improvement_tip }}</p>
            </div>

            <!-- Storyboard Pacing Breakdown -->
            <div v-if="latestAnalysis.storyboard?.length" class="space-y-2">
              <div class="text-xs font-semibold text-slate-200">分镜节奏与留存结构拆解</div>
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div
                  v-for="(sb, idx) in latestAnalysis.storyboard"
                  :key="idx"
                  class="p-3 rounded-xl bg-canvas/80 border border-border/60 space-y-1"
                >
                  <div class="text-xs font-semibold text-cyan-300">{{ sb.stage }}</div>
                  <div class="text-[11px] text-slate-200"><strong>画面：</strong>{{ sb.visual }}</div>
                  <div class="text-[11px] text-slate-400"><strong>目的：</strong>{{ sb.purpose }}</div>
                  <div class="text-[11px] text-violet-300"><strong>技巧：</strong>{{ sb.tip }}</div>
                </div>
              </div>
            </div>
          </div>

          <!-- Rewritten Scripts -->
          <div class="glass-panel p-5 space-y-4">
            <h2 class="font-semibold text-white">同款二创口播脚本（3 套风格）</h2>
            <div class="space-y-3">
              <div
                v-for="(rw, idx) in latestAnalysis.rewrites"
                :key="idx"
                class="glass-card p-4 space-y-2.5"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="px-2.5 py-0.5 rounded-full text-xs font-medium bg-violet-500/20 text-violet-200">
                      {{ rw.style }}
                    </span>
                    <span class="text-xs font-mono text-slate-400">约 {{ rw.estimated_seconds }}s</span>
                  </div>
                  <button
                    class="btn-secondary !py-1 !px-2.5 text-xs"
                    @click="copyText(rw.script, `rw_${idx}`)"
                  >
                    <Check v-if="copiedKey === `rw_${idx}`" class="w-3.5 h-3.5 text-emerald-400" />
                    <Copy v-else class="w-3.5 h-3.5" />
                    复制脚本
                  </button>
                </div>
                <pre class="whitespace-pre-wrap font-sans text-xs text-slate-200 leading-relaxed bg-canvas/70 p-3 rounded-xl border border-border/50">{{ rw.script }}</pre>
              </div>
            </div>
          </div>

          <!-- Titles & Hashtags -->
          <div class="glass-panel p-5 space-y-3">
            <h2 class="font-semibold text-white">推荐爆款标题与流量标签</h2>
            <div class="space-y-2">
              <div
                v-for="(title, idx) in latestAnalysis.titles"
                :key="idx"
                class="flex items-center justify-between gap-3 p-2.5 rounded-xl bg-canvas/75 border border-border/60"
              >
                <span class="text-xs text-slate-100">{{ title }}</span>
                <button class="btn-secondary !py-1 !px-2.5 text-[11px] shrink-0" @click="sendTitleToPublish(title)">
                  <Send class="w-3 h-3 text-emerald-400" />
                  用于发布
                </button>
              </div>
            </div>
            <div class="flex flex-wrap gap-1.5 pt-2">
              <span
                v-for="tag in latestAnalysis.hashtags"
                :key="tag"
                class="px-2.5 py-1 rounded-lg text-xs bg-cyan-500/10 text-cyan-300 border border-cyan-500/25"
              >
                {{ tag }}
              </span>
            </div>
          </div>
        </template>
      </section>
    </div>
  </div>
</template>
