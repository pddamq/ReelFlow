<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Film,
  Link2,
  Play,
  Sparkles,
  Trash2,
  Upload,
  Wand2,
} from 'lucide-vue-next'
import { api } from '@/api/client'
import StatusBadge from '@/components/StatusBadge.vue'
import VideoPreviewModal from '@/components/VideoPreviewModal.vue'
import { useAppStore } from '@/stores/app'
import type { MediaAsset } from '@/types'

const router = useRouter()
const store = useAppStore()

const assets = ref<MediaAsset[]>([])
const urlInput = ref('')
const customTitle = ref('')
const loadingParse = ref(false)
const loadingDemo = ref(false)
const uploading = ref(false)
const previewAsset = ref<MediaAsset | null>(null)
const fileInputRef = ref<HTMLInputElement | null>(null)

async function loadAssets() {
  assets.value = await api.listMedia()
}

onMounted(loadAssets)

async function handleParse() {
  if (!urlInput.value.trim()) return
  loadingParse.value = true
  try {
    const asset = await api.parseMedia(urlInput.value.trim(), true, customTitle.value.trim() || undefined)
    urlInput.value = ''
    customTitle.value = ''
    store.notify(`解析入库成功：${asset.title} (${asset.parser_adapter})`, 'success')
    await loadAssets()
    store.refreshOverview()
  } catch (e) {
    store.notify(`解析失败: ${e}`, 'error')
  } finally {
    loadingParse.value = false
  }
}

async function handleCreateDemo() {
  loadingDemo.value = true
  try {
    const asset = await api.createDemoMedia('抖音高完播 AI 教程测试视频', 14)
    store.notify(`FFmpeg 演示视频已就绪：${asset.title}`, 'success')
    await loadAssets()
    store.refreshOverview()
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    loadingDemo.value = false
  }
}

async function handleFileSelect(evt: Event) {
  const input = evt.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  uploading.value = true
  try {
    const asset = await api.uploadMedia(file)
    store.notify(`本地视频导入成功：${asset.title}`, 'success')
    await loadAssets()
    store.refreshOverview()
  } catch (e) {
    store.notify(`上传失败: ${e}`, 'error')
  } finally {
    uploading.value = false
    input.value = ''
  }
}

async function handleOneClickPipeline(asset: MediaAsset) {
  try {
    await api.runFullPipeline(asset.id, {
      target_niche: 'AI科技与效率工具',
      tone: '干货犀利',
      auto_clip: true,
      vertical_clip: true,
    })
    store.drawerOpen = true
    store.notify(`已启动「${asset.title}」全自动流水线，可在右侧抽屉查看实时进度`, 'success')
  } catch (e) {
    store.notify(String(e), 'error')
  }
}

async function handleDelete(id: string) {
  try {
    await api.deleteMedia(id)
    assets.value = assets.value.filter((a) => a.id !== id)
    store.notify('素材已删除', 'info')
    store.refreshOverview()
  } catch (e) {
    store.notify(`删除失败: ${e}`, 'error')
  }
}

function formatSize(bytes: number) {
  if (!bytes) return '0 KB'
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}
</script>

<template>
  <div class="space-y-6">
    <!-- Ingestion Control Panel -->
    <section class="glass-panel p-6 space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 class="text-xl font-bold text-white">素材解析与本地视频库</h1>
          <p class="text-xs text-slate-400 mt-1">
            支持直接粘贴抖音 / TikTok / B站 分享口令或直链，也支持拖拽上传本地 MP4 或用 FFmpeg 一键合成测试样本。
          </p>
        </div>
        <div class="flex flex-wrap gap-2">
          <input
            ref="fileInputRef"
            type="file"
            accept="video/*"
            class="hidden"
            @change="handleFileSelect"
          />
          <button class="btn-secondary text-xs" :disabled="uploading" @click="fileInputRef?.click()">
            <Upload class="w-4 h-4 text-cyan-400" />
            {{ uploading ? '上传中...' : '上传本地视频' }}
          </button>
          <button class="btn-secondary text-xs" :disabled="loadingDemo" @click="handleCreateDemo">
            <Film class="w-4 h-4 text-violet-400" />
            {{ loadingDemo ? 'FFmpeg 生成中...' : '生成 FFmpeg 样例视频' }}
          </button>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-12 gap-3">
        <div class="md:col-span-7 relative">
          <Link2 class="w-4 h-4 text-slate-500 absolute left-3.5 top-3.5" />
          <input
            v-model="urlInput"
            type="text"
            class="input-field !pl-10"
            placeholder="粘贴抖音/TikTok/B站分享口令或 MP4 视频直链，例如：https://v.douyin.com/..."
            @keyup.enter="handleParse"
          />
        </div>
        <div class="md:col-span-3">
          <input
            v-model="customTitle"
            type="text"
            class="input-field"
            placeholder="自定义标题（可选）"
          />
        </div>
        <div class="md:col-span-2">
          <button class="btn-primary w-full h-full" :disabled="loadingParse || !urlInput.trim()" @click="handleParse">
            {{ loadingParse ? '解析中...' : '解析入库' }}
          </button>
        </div>
      </div>
    </section>

    <!-- Assets Grid -->
    <section v-if="assets.length === 0" class="glass-panel p-14 text-center space-y-3">
      <Film class="w-10 h-10 text-slate-600 mx-auto" />
      <h3 class="text-slate-200 font-medium">本地素材库为空</h3>
      <p class="text-xs text-slate-400 max-w-md mx-auto">
        点击右上角「生成 FFmpeg 样例视频」或上传本地 MP4，即可立刻体验语音转字幕、AI 爆款拆解与 9:16 竖屏切片。
      </p>
    </section>

    <section v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
      <article v-for="asset in assets" :key="asset.id" class="glass-card overflow-hidden flex flex-col">
        <!-- Thumbnail -->
        <div class="relative aspect-video bg-slate-950 overflow-hidden group">
          <img
            v-if="asset.thumbnail_url"
            :src="asset.thumbnail_url"
            :alt="asset.title"
            class="w-full h-full object-cover group-hover:scale-105 transition duration-300"
          />
          <div v-else class="w-full h-full flex flex-col items-center justify-center text-slate-500 text-xs gap-2 p-4 text-center">
            <Film class="w-8 h-8 text-slate-700" />
            <span>仅元数据（可配置外部解析 Sidecar 或上传视频）</span>
          </div>

          <button
            v-if="asset.video_url"
            class="absolute inset-0 bg-black/35 opacity-0 group-hover:opacity-100 transition flex items-center justify-center"
            @click="previewAsset = asset"
          >
            <span class="w-12 h-12 rounded-full bg-violet-600/90 text-white flex items-center justify-center shadow-lg">
              <Play class="w-5 h-5 fill-current ml-0.5" />
            </span>
          </button>

          <div class="absolute top-2.5 left-2.5 flex items-center gap-1.5">
            <span class="px-2 py-0.5 rounded-md text-[10px] font-semibold uppercase bg-black/70 text-cyan-300 border border-white/10">
              {{ asset.platform }}
            </span>
            <StatusBadge :status="asset.status" />
          </div>

          <span
            v-if="asset.duration > 0"
            class="absolute bottom-2 right-2 px-2 py-0.5 rounded bg-black/75 text-[11px] font-mono text-white"
          >
            {{ asset.duration.toFixed(1) }}s · {{ asset.width }}x{{ asset.height }}
          </span>
        </div>

        <!-- Body -->
        <div class="p-4 flex-1 flex flex-col justify-between space-y-3">
          <div>
            <h3 class="font-semibold text-sm text-white line-clamp-2">{{ asset.title }}</h3>
            <p class="text-xs text-slate-400 mt-1">
              {{ asset.author }} · {{ formatSize(asset.file_size) }} · <span class="font-mono">{{ asset.parser_adapter }}</span>
            </p>
            <p v-if="asset.description" class="text-[11px] text-slate-500 mt-2 line-clamp-2">
              {{ asset.description }}
            </p>
          </div>

          <div class="pt-3 border-t border-border/60 flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-1.5">
              <button
                class="btn-primary !py-1.5 !px-2.5 !text-xs"
                @click="handleOneClickPipeline(asset)"
              >
                <Wand2 class="w-3.5 h-3.5" />
                一键全链路
              </button>
              <button
                class="btn-secondary !py-1.5 !px-2.5 !text-xs"
                @click="router.push({ path: '/ai', query: { media_id: asset.id } })"
              >
                <Sparkles class="w-3.5 h-3.5 text-violet-400" />
                AI 拆解
              </button>
            </div>
            <button class="btn-danger !p-1.5" title="删除素材" @click="handleDelete(asset.id)">
              <Trash2 class="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </article>
    </section>

    <VideoPreviewModal
      :open="!!previewAsset"
      :title="previewAsset?.title || ''"
      :video-url="previewAsset?.video_url || ''"
      @close="previewAsset = null"
    />
  </div>
</template>
