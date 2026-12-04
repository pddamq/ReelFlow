<script setup lang="ts">
import { onMounted } from 'vue'
import { Activity, BookOpen, Globe, Sparkles } from 'lucide-vue-next'
import SidebarNav from '@/components/SidebarNav.vue'
import TaskDrawer from '@/components/TaskDrawer.vue'
import { useAppStore } from '@/stores/app'

const store = useAppStore()

onMounted(() => {
  store.refreshOverview()
  store.connectWebSocket()
})
</script>

<template>
  <div class="flex h-screen overflow-hidden bg-canvas text-slate-100">
    <!-- Left Sidebar -->
    <SidebarNav />

    <!-- Main Workspace -->
    <div class="flex flex-1 flex-col min-w-0 overflow-hidden">
      <!-- Top Bar -->
      <header class="h-16 px-6 border-b border-border/80 bg-panel/70 backdrop-blur-md flex items-center justify-between shrink-0">
        <div class="flex items-center gap-3">
          <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-violet-500/15 text-violet-300 border border-violet-500/30">
            <Sparkles class="w-3.5 h-3.5" />
            {{ store.t.localFirstBadge }}
          </span>
          <span
            class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border"
            :class="
              store.wsConnected
                ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                : 'bg-amber-500/10 text-amber-300 border-amber-500/30'
            "
          >
            <span
              class="w-2 h-2 rounded-full"
              :class="store.wsConnected ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'"
            />
            {{ store.wsConnected ? store.t.wsConnected : store.t.wsOffline }}
          </span>
        </div>

        <div class="flex items-center gap-2.5">
          <a
            href="/docs"
            target="_blank"
            class="btn-secondary !py-1.5 !px-3 text-xs"
          >
            <BookOpen class="w-3.5 h-3.5 text-cyan-400" />
            {{ store.t.apiDocs }}
          </a>

          <button class="btn-secondary !py-1.5 !px-3 text-xs" @click="store.toggleLocale()">
            <Globe class="w-3.5 h-3.5 text-violet-400" />
            {{ store.locale === 'zh' ? 'EN' : '中文' }}
          </button>

          <button
            class="btn-secondary !py-1.5 !px-3 text-xs relative"
            @click="store.drawerOpen = true; store.refreshJobs()"
          >
            <Activity class="w-3.5 h-3.5 text-emerald-400" />
            {{ store.t.taskCenter }}
            <span
              v-if="store.runningJobsCount > 0"
              class="ml-1 px-1.5 py-0.2 rounded-full text-[10px] font-bold bg-violet-600 text-white"
            >
              {{ store.runningJobsCount }}
            </span>
          </button>
        </div>
      </header>

      <!-- Route Content -->
      <main class="flex-1 overflow-y-auto p-6">
        <div class="max-w-7xl mx-auto">
          <router-view />
        </div>
      </main>
    </div>

    <!-- Real-time Task Drawer -->
    <TaskDrawer />

    <!-- Global Toasts -->
    <div class="fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm">
      <div
        v-for="toast in store.toasts"
        :key="toast.id"
        class="px-4 py-3 rounded-xl text-sm shadow-2xl border backdrop-blur-md transition-all"
        :class="{
          'bg-emerald-950/90 border-emerald-500/40 text-emerald-100': toast.kind === 'success',
          'bg-rose-950/90 border-rose-500/40 text-rose-100': toast.kind === 'error',
          'bg-slate-900/90 border-violet-500/40 text-slate-100': toast.kind === 'info',
        }"
      >
        {{ toast.text }}
      </div>
    </div>
  </div>
</template>
