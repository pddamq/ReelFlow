<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import {
  Bot,
  Clapperboard,
  Film,
  LayoutDashboard,
  Radio,
  Send,
  Settings,
  Sparkles,
  Terminal,
} from 'lucide-vue-next'
import { useAppStore } from '@/stores/app'

const route = useRoute()
const store = useAppStore()

const navItems = computed(() => [
  { path: '/', label: store.t.navDashboard, icon: LayoutDashboard },
  { path: '/douyin-cli', label: store.t.navDouyinCli, icon: Terminal, badge: 'NEW' },
  { path: '/studio', label: store.t.navStudio, icon: Film },
  { path: '/ai', label: store.t.navAI, icon: Sparkles },
  { path: '/live', label: store.t.navLive, icon: Radio },
  { path: '/publish', label: store.t.navPublish, icon: Send },
  { path: '/mcp', label: store.t.navMcp, icon: Bot },
  { path: '/settings', label: store.t.navSettings, icon: Settings },
])
</script>

<template>
  <aside class="w-64 shrink-0 border-r border-border/80 bg-panel/90 backdrop-blur-xl flex flex-col">
    <!-- Brand -->
    <div class="h-16 px-5 border-b border-border/70 flex items-center gap-3">
      <div class="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-600 to-cyan-500 flex items-center justify-center shadow-lg shadow-violet-900/40">
        <Clapperboard class="w-5 h-5 text-white" />
      </div>
      <div class="min-w-0">
        <div class="font-bold tracking-tight text-base text-white flex items-center gap-1.5">
          ReelFlow
          <span class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
            v0.2
          </span>
        </div>
        <div class="text-[11px] text-slate-400 truncate">{{ store.t.brandSubtitle }}</div>
      </div>
    </div>

    <!-- Navigation -->
    <nav class="flex-1 p-3 space-y-1 overflow-y-auto">
      <router-link
        v-for="item in navItems"
        :key="item.path"
        :to="item.path"
        class="flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all"
        :class="
          route.path === item.path
            ? 'bg-gradient-to-r from-violet-600/25 to-cyan-500/15 text-white border border-violet-500/40 shadow-sm'
            : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border border-transparent'
        "
      >
        <component
          :is="item.icon"
          class="w-4 h-4 shrink-0"
          :class="route.path === item.path ? 'text-cyan-300' : 'text-slate-400'"
        />
        <span class="flex-1">{{ item.label }}</span>
        <span
          v-if="(item as any).badge"
          class="text-[9px] font-bold px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
        >
          {{ (item as any).badge }}
        </span>
      </router-link>
    </nav>

    <!-- Footer Engine Summary -->
    <div class="p-3.5 m-3 rounded-xl bg-canvas/80 border border-border/80 text-xs space-y-2">
      <div class="flex items-center justify-between text-slate-300 font-medium">
        <span>MCP Server</span>
        <span class="text-emerald-400 flex items-center gap-1">
          <span class="w-1.5 h-1.5 rounded-full bg-emerald-400" />
          11 Tools
        </span>
      </div>
      <div class="flex items-center justify-between text-slate-400">
        <span>Douyin CLI</span>
        <span :class="store.overview?.engines.douyin_cli_installed ? 'text-emerald-400' : 'text-amber-400'">
          {{ store.overview?.engines.douyin_cli_installed ? 'Installed' : 'Not Installed' }}
        </span>
      </div>
      <div class="flex items-center justify-between text-slate-400">
        <span>FFmpeg Engine</span>
        <span :class="store.overview?.engines.ffmpeg ? 'text-cyan-400' : 'text-rose-400'">
          {{ store.overview?.engines.ffmpeg ? 'Online' : 'Missing' }}
        </span>
      </div>
      <div class="flex items-center justify-between text-slate-400">
        <span>LLM Provider</span>
        <span class="text-violet-300 truncate max-w-[110px]">
          {{ store.overview?.engines.llm_configured ? store.overview?.engines.llm_provider : 'Local Heuristic' }}
        </span>
      </div>
    </div>
  </aside>
</template>
