<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  Download,
  Play,
  Plus,
  Radio,
  Scissors,
  Sparkles,
  Trash2,
} from 'lucide-vue-next'
import { api } from '@/api/client'
import StatusBadge from '@/components/StatusBadge.vue'
import VideoPreviewModal from '@/components/VideoPreviewModal.vue'
import { useAppStore } from '@/stores/app'
import type { HighlightClip, LiveRoom, MediaAsset } from '@/types'

const store = useAppStore()
const rooms = ref<LiveRoom[]>([])
const clips = ref<HighlightClip[]>([])
const assets = ref<MediaAsset[]>([])

// Add room form
const roomPlatform = ref('douyin')
const streamerName = ref('科技AI直播间')
const roomUrl = ref('https://live.douyin.com/reelflow-demo')
const addingRoom = ref(false)
const recordingId = ref('')

// Manual / Auto clip form
const clipMediaId = ref('')
const startSec = ref(0)
const endSec = ref(5)
const vertical = ref(true)
const clipTitle = ref('黄金高能片段')
const slicing = ref(false)
const autoClipping = ref(false)

const previewClip = ref<HighlightClip | null>(null)
const selectedRoom = ref<LiveRoom | null>(null)

const maxDanmaku = computed(() => {
  const pts = selectedRoom.value?.danmaku_timeline || []
  return Math.max(1, ...pts.map((p) => p.count))
})

async function refreshAll() {
  const [r, c, m] = await Promise.all([api.listLiveRooms(), api.listClips(), api.listMedia()])
  rooms.value = r
  clips.value = c
  assets.value = m
  if (!selectedRoom.value || !r.some((x) => x.id === selectedRoom.value?.id)) {
    selectedRoom.value = r[0] || null
  }
  if (!clipMediaId.value || !m.some((x) => x.id === clipMediaId.value)) {
    clipMediaId.value = m[0]?.id || ''
  }
}

onMounted(refreshAll)

async function handleAddRoom() {
  if (!roomUrl.value.trim()) return
  addingRoom.value = true
  try {
    const room = await api.createLiveRoom({
      platform: roomPlatform.value,
      room_url: roomUrl.value.trim(),
      streamer_name: streamerName.value.trim() || '直播间',
      auto_record: true,
      auto_clip: true,
    })
    selectedRoom.value = room
    store.notify(`已添加直播监控：${room.streamer_name}`, 'success')
    await refreshAll()
  } catch (e) {
    store.notify(String(e), 'error')
  } finally {
    addingRoom.value = false
  }
}

async function handleRecord(room: LiveRoom) {
  recordingId.value = room.id
  try {
    const res = await api.recordLiveRoom(room.id, 12, true)
    clipMediaId.value = res.media_id
    store.notify(`录播采集完成（${res.duration}s），已自动生成弹幕热词峰值曲线！`, 'success')
    await refreshAll()
    selectedRoom.value = rooms.value.find((r) => r.id === room.id) || null
  } catch (e) {
    store.notify(`录制失败: ${e}`, 'error')
  } finally {
    recordingId.value = ''
  }
}

async function handleAutoClip(mediaId?: string, liveRoomId = '') {
  const targetMedia = mediaId || clipMediaId.value
  if (!targetMedia) {
    store.notify('请先录制直播或选择一个本地视频素材', 'error')
    return
  }
  autoClipping.value = true
  try {
    const created = await api.autoDetectClips({
      media_id: targetMedia,
      live_room_id: liveRoomId,
      clip_count: 2,
      clip_duration: 4.5,
      vertical: vertical.value,
    })
    store.notify(`FFmpeg 已自动渲染 ${created.length} 条高光切片！`, 'success')
    await refreshAll()
  } catch (e) {
    store.notify(`切片失败: ${e}`, 'error')
  } finally {
    autoClipping.value = false
  }
}

async function handleManualClip() {
  if (!clipMediaId.value) return
  if (Number(endSec.value) <= Number(startSec.value)) {
    store.notify('结束秒数必须大于开始秒数', 'error')
    return
  }
  slicing.value = true
  try {
    await api.createClip({
      media_id: clipMediaId.value,
      title: clipTitle.value || '手动切片',
      start_sec: Number(startSec.value),
      end_sec: Number(endSec.value),
      vertical: vertical.value,
    })
    store.notify('自定义区间 FFmpeg 切片完成！', 'success')
    await refreshAll()
  } catch (e) {
    store.notify(`切片失败: ${e}`, 'error')
  } finally {
    slicing.value = false
  }
}

async function handleDeleteRoom(id: string) {
  try {
    await api.deleteLiveRoom(id)
    if (selectedRoom.value?.id === id) selectedRoom.value = null
    await refreshAll()
  } catch (e) {
    store.notify(`删除失败: ${e}`, 'error')
  }
}

async function handleDeleteClip(id: string) {
  try {
    await api.deleteClip(id)
    await refreshAll()
  } catch (e) {
    store.notify(`删除失败: ${e}`, 'error')
  }
}
</script>

<template>
  <div class="space-y-6">
    <!-- Add Live Room -->
    <section class="glass-panel p-6 space-y-4">
      <div>
        <h1 class="text-xl font-bold text-white">直播值守录制 & AI 高光切片</h1>
        <p class="text-xs text-slate-400 mt-1">
          兼容 DouyinLiveRecorder（MIT）生态规范与 FFmpeg 直录，支持弹幕密度峰值分析与 9:16 竖屏一键裁切。
        </p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-12 gap-3">
        <select v-model="roomPlatform" class="input-field md:col-span-2">
          <option value="douyin">抖音直播</option>
          <option value="tiktok">TikTok Live</option>
          <option value="bilibili">B站直播</option>
          <option value="kuaishou">快手直播</option>
        </select>
        <input v-model="streamerName" class="input-field md:col-span-3" placeholder="主播名称" />
        <input v-model="roomUrl" class="input-field md:col-span-5" placeholder="直播间 URL 或 HLS(.m3u8) / FLV 流地址" />
        <button class="btn-primary md:col-span-2" :disabled="addingRoom" @click="handleAddRoom">
          <Plus class="w-4 h-4" />
          添加监控
        </button>
      </div>
    </section>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <!-- Left: Monitored Live Rooms & Danmaku Heat Chart -->
      <section class="lg:col-span-6 space-y-5">
        <div class="glass-panel p-5 space-y-3">
          <h2 class="font-semibold text-sm text-white">监控直播间列表</h2>

          <div v-if="rooms.length === 0" class="py-10 text-center text-xs text-slate-500">
            暂无监控直播间，先在上方添加一个演示直播间即可体验录播与高光切片。
          </div>

          <div v-else class="space-y-3">
            <div
              v-for="room in rooms"
              :key="room.id"
              class="glass-card p-4 space-y-3 cursor-pointer"
              :class="selectedRoom?.id === room.id ? '!border-cyan-500/60' : ''"
              @click="selectedRoom = room"
            >
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <div class="flex items-center gap-2">
                    <Radio class="w-4 h-4 text-rose-400 shrink-0" />
                    <span class="font-semibold text-sm text-white truncate">{{ room.streamer_name }}</span>
                    <span class="text-[10px] uppercase px-1.5 py-0.5 rounded bg-slate-800 text-cyan-300">
                      {{ room.platform }}
                    </span>
                  </div>
                  <div class="text-xs text-slate-400 truncate mt-1 font-mono">{{ room.room_url }}</div>
                </div>
                <StatusBadge :status="room.status" />
              </div>

              <div class="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-border/60">
                <div class="flex gap-2">
                  <button
                    class="btn-primary !py-1.5 !px-3 !text-xs"
                    :disabled="recordingId === room.id"
                    @click.stop="handleRecord(room)"
                  >
                    <Radio class="w-3.5 h-3.5" />
                    {{ recordingId === room.id ? 'FFmpeg 录制中...' : '采集录播样本' }}
                  </button>
                  <button
                    v-if="room.last_media_id"
                    class="btn-secondary !py-1.5 !px-3 !text-xs"
                    :disabled="autoClipping"
                    @click.stop="handleAutoClip(room.last_media_id, room.id)"
                  >
                    <Sparkles class="w-3.5 h-3.5 text-amber-400" />
                    按弹幕峰值切片
                  </button>
                </div>
                <button class="btn-danger !p-1.5" @click.stop="handleDeleteRoom(room.id)">
                  <Trash2 class="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Danmaku Heat Visualization -->
        <div v-if="selectedRoom && selectedRoom.danmaku_timeline.length" class="glass-panel p-5 space-y-3">
          <div class="flex items-center justify-between">
            <h3 class="font-semibold text-sm text-white">弹幕热词峰值曲线 — {{ selectedRoom.streamer_name }}</h3>
            <span class="text-[11px] text-cyan-300 font-mono">{{ selectedRoom.danmaku_timeline.length }}s 时间线</span>
          </div>
          <div class="h-36 flex items-end gap-1.5 pt-4 px-2 bg-canvas/80 rounded-xl border border-border/60">
            <div
              v-for="pt in selectedRoom.danmaku_timeline"
              :key="pt.second"
              class="flex-1 flex flex-col items-center justify-end h-full group relative"
            >
              <div
                class="w-full rounded-t-md transition-all"
                :class="pt.count > maxDanmaku * 0.65 ? 'bg-gradient-to-t from-rose-500 to-amber-400' : 'bg-gradient-to-t from-violet-600/70 to-cyan-400/70'"
                :style="{ height: `${Math.max(12, Math.round((pt.count / maxDanmaku) * 100))}%` }"
                :title="`${pt.second}s: ${pt.count}条弹幕 (${pt.top_words.join(', ')})`"
              />
              <span class="text-[9px] font-mono text-slate-500 mt-1">{{ pt.second }}s</span>
            </div>
          </div>
        </div>
      </section>

      <!-- Right: Slicer Studio & Rendered Clips -->
      <section class="lg:col-span-6 space-y-5">
        <div class="glass-panel p-5 space-y-4">
          <h2 class="font-semibold text-sm text-white">FFmpeg 高光切片工作台</h2>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div class="sm:col-span-2">
              <label class="text-xs text-slate-400 block mb-1">源视频素材</label>
              <select v-model="clipMediaId" class="input-field">
                <option v-for="a in assets" :key="a.id" :value="a.id">
                  {{ a.title }} ({{ a.duration.toFixed(1) }}s)
                </option>
              </select>
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">开始秒数 (Start)</label>
              <input v-model.number="startSec" type="number" step="0.5" min="0" class="input-field" />
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">结束秒数 (End)</label>
              <input v-model.number="endSec" type="number" step="0.5" min="1" class="input-field" />
            </div>
            <div class="sm:col-span-2 flex items-center justify-between gap-3">
              <input v-model="clipTitle" class="input-field" placeholder="切片标题" />
              <label class="flex items-center gap-2 text-xs text-slate-200 shrink-0 cursor-pointer">
                <input v-model="vertical" type="checkbox" class="rounded accent-violet-500" />
                9:16 竖屏裁剪
              </label>
            </div>
          </div>

          <div class="flex flex-wrap gap-2">
            <button class="btn-primary text-xs" :disabled="!clipMediaId || slicing" @click="handleManualClip">
              <Scissors class="w-3.5 h-3.5" />
              {{ slicing ? 'FFmpeg 裁剪中...' : '手动区间出片' }}
            </button>
            <button class="btn-secondary text-xs" :disabled="!clipMediaId || autoClipping" @click="handleAutoClip()">
              <Sparkles class="w-3.5 h-3.5 text-cyan-400" />
              {{ autoClipping ? 'AI 定位渲染中...' : 'AI 自动切 2 条高光' }}
            </button>
          </div>
        </div>

        <!-- Clips List -->
        <div class="glass-panel p-5 space-y-3">
          <h2 class="font-semibold text-sm text-white">已渲染高光成片（{{ clips.length }}）</h2>
          <div v-if="clips.length === 0" class="py-10 text-center text-xs text-slate-500">
            暂无切片成片，点击上方按钮即可用本机 FFmpeg 实时生成 MP4。
          </div>

          <div v-else class="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div v-for="clip in clips" :key="clip.id" class="glass-card overflow-hidden flex flex-col">
              <div class="relative aspect-[9/12] max-h-52 bg-black overflow-hidden group">
                <img
                  v-if="clip.thumbnail_url"
                  :src="clip.thumbnail_url"
                  class="w-full h-full object-cover"
                />
                <button
                  v-if="clip.video_url"
                  class="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition flex items-center justify-center"
                  @click="previewClip = clip"
                >
                  <span class="w-11 h-11 rounded-full bg-cyan-500 text-white flex items-center justify-center">
                    <Play class="w-5 h-5 fill-current ml-0.5" />
                  </span>
                </button>
                <span class="absolute top-2 left-2 px-2 py-0.5 rounded bg-black/75 text-[10px] font-mono text-amber-300">
                  Score {{ clip.score }} · {{ clip.vertical ? '9:16' : '原比例' }}
                </span>
                <span class="absolute bottom-2 right-2 px-2 py-0.5 rounded bg-black/75 text-[10px] font-mono text-white">
                  {{ clip.start_sec }}s - {{ clip.end_sec }}s
                </span>
              </div>
              <div class="p-3 space-y-2 flex-1 flex flex-col justify-between">
                <div>
                  <div class="text-xs font-semibold text-white line-clamp-1">{{ clip.title }}</div>
                  <div class="text-[11px] text-slate-400 mt-0.5 line-clamp-2">{{ clip.reason }}</div>
                </div>
                <div class="flex items-center justify-between pt-2 border-t border-border/50">
                  <a v-if="clip.video_url" :href="clip.video_url" download class="btn-secondary !py-1 !px-2 text-[11px]">
                    <Download class="w-3 h-3" />
                    下载
                  </a>
                  <button class="btn-danger !p-1" @click="handleDeleteClip(clip.id)">
                    <Trash2 class="w-3 h-3" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>

    <VideoPreviewModal
      :open="!!previewClip"
      :title="previewClip?.title || ''"
      :video-url="previewClip?.video_url || ''"
      @close="previewClip = null"
    />
  </div>
</template>
