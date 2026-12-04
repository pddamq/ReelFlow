<script setup lang="ts">
import { Download, X } from 'lucide-vue-next'

defineProps<{
  open: boolean
  title: string
  videoUrl: string
}>()

defineEmits<{
  (e: 'close'): void
}>()
</script>

<template>
  <div
    v-if="open"
    class="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
    @click.self="$emit('close')"
  >
    <div class="glass-panel w-full max-w-3xl overflow-hidden">
      <div class="px-5 py-3.5 border-b border-border flex items-center justify-between">
        <h3 class="font-semibold text-white truncate pr-4">{{ title }}</h3>
        <div class="flex items-center gap-2">
          <a v-if="videoUrl" :href="videoUrl" download class="btn-secondary !py-1.5 !px-3 text-xs">
            <Download class="w-3.5 h-3.5" />
            下载 MP4
          </a>
          <button class="p-1.5 rounded-lg hover:bg-slate-800 text-slate-300" @click="$emit('close')">
            <X class="w-4 h-4" />
          </button>
        </div>
      </div>
      <div class="p-4 bg-black flex items-center justify-center">
        <video
          v-if="videoUrl"
          :src="videoUrl"
          controls
          autoplay
          class="max-h-[70vh] w-full rounded-lg"
        />
        <div v-else class="py-16 text-sm text-slate-400">暂无本地视频文件</div>
      </div>
    </div>
  </div>
</template>
