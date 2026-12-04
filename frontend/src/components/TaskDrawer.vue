<script setup lang="ts">
import { RefreshCw, X } from 'lucide-vue-next'
import StatusBadge from '@/components/StatusBadge.vue'
import { useAppStore } from '@/stores/app'

const store = useAppStore()
</script>

<template>
  <transition name="fade">
    <div
      v-if="store.drawerOpen"
      class="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm flex justify-end"
      @click.self="store.drawerOpen = false"
    >
      <div class="w-full max-w-md h-full bg-panel border-l border-border flex flex-col shadow-2xl">
        <div class="h-16 px-5 border-b border-border flex items-center justify-between">
          <div>
            <h3 class="font-semibold text-white">实时任务调度中心 / Pipeline Jobs</h3>
            <p class="text-xs text-slate-400">WebSocket 实时同步解析、转写、切片与发布日志</p>
          </div>
          <div class="flex items-center gap-2">
            <button class="p-2 rounded-lg hover:bg-slate-800 text-slate-300" @click="store.refreshJobs()">
              <RefreshCw class="w-4 h-4" />
            </button>
            <button class="p-2 rounded-lg hover:bg-slate-800 text-slate-300" @click="store.drawerOpen = false">
              <X class="w-4 h-4" />
            </button>
          </div>
        </div>

        <div class="flex-1 overflow-y-auto p-4 space-y-3">
          <div
            v-if="store.jobs.length === 0"
            class="text-center py-12 text-sm text-slate-500"
          >
            暂无任务记录，在工作台发起解析、AI拆解或切片后会实时展示在这里。
          </div>

          <div
            v-for="job in store.jobs"
            :key="job.id"
            class="glass-card p-3.5 space-y-2.5"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="text-sm font-medium text-slate-100 truncate">{{ job.title }}</div>
                <div class="text-[11px] text-slate-400 font-mono">{{ job.job_type }} · {{ job.id }}</div>
              </div>
              <StatusBadge :status="job.status" />
            </div>

            <div class="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
              <div
                class="h-full rounded-full transition-all duration-300"
                :class="job.status === 'failed' ? 'bg-rose-500' : 'bg-gradient-to-r from-violet-500 to-cyan-400'"
                :style="{ width: `${job.progress}%` }"
              />
            </div>

            <div class="text-xs text-slate-300">{{ job.message }}</div>

            <div
              v-if="job.logs && job.logs.length"
              class="bg-canvas/90 rounded-lg p-2.5 text-[11px] font-mono text-slate-400 max-h-28 overflow-y-auto space-y-1 border border-border/60"
            >
              <div v-for="(line, idx) in job.logs.slice(-6)" :key="idx" class="break-all">
                {{ line }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </transition>
</template>
