<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Bot, Check, Copy, Play, Terminal } from 'lucide-vue-next'
import { api } from '@/api/client'
import { useAppStore } from '@/stores/app'
import { copyToClipboard } from '@/utils/clipboard'
import type { MCPToolSchema } from '@/types'

const store = useAppStore()
const tools = ref<MCPToolSchema[]>([])
const configJson = ref('')
const selectedTool = ref<MCPToolSchema | null>(null)
const argsInput = ref('{}')
const invokeOutput = ref('')
const invoking = ref(false)
const copied = ref(false)

const latestMediaId = ref('med_xxx')

function getExampleArgs(toolName: string): Record<string, unknown> {
  const mid = latestMediaId.value
  const map: Record<string, Record<string, unknown>> = {
    reelflow_system_status: {},
    reelflow_parse_video: { url: 'demo', download: true },
    reelflow_list_media: { limit: 10 },
    reelflow_transcribe_media: { media_id: mid, language: 'zh' },
    reelflow_analyze_viral: { media_id: mid, target_niche: 'AI科技', tone: '干货犀利' },
    reelflow_clip_highlight: { media_id: mid, start_sec: 0, end_sec: 5, vertical: true, title: 'MCP 切片' },
    reelflow_schedule_publish: { media_id: mid, platform: 'douyin', title: 'MCP 自动排期发布', tags: ['#AI', '#开源'], publish_now: false },
    reelflow_douyin_oauth_url: { scopes: 'user_info,video.create.bind,video.data.bind' },
    reelflow_douyin_cli_status: {},
    reelflow_douyin_cli_video_text: { target: 'https://v.douyin.com/demo/' },
    reelflow_douyin_cli_videos: { count: 10 },
  }
  return map[toolName] || {}
}

onMounted(async () => {
  const [info, media] = await Promise.all([api.getMcpInfo(), api.listMedia()])
  if (media.length > 0) {
    latestMediaId.value = media[0].id
  }
  tools.value = info.tools
  configJson.value = JSON.stringify(info.claude_desktop_config, null, 2)
  if (info.tools.length > 0) {
    selectTool(info.tools[0])
  }
})

function selectTool(tool: MCPToolSchema) {
  selectedTool.value = tool
  argsInput.value = JSON.stringify(getExampleArgs(tool.name), null, 2)
  invokeOutput.value = ''
}

async function copyConfig() {
  const ok = await copyToClipboard(configJson.value)
  if (!ok) {
    store.notify('复制失败，请手动复制配置', 'error')
    return
  }
  copied.value = true
  store.notify('MCP 配置 JSON 已复制，可直接粘贴到 Claude Desktop / Cursor！', 'success')
  window.setTimeout(() => (copied.value = false), 2000)
}

async function runTool() {
  if (!selectedTool.value) return
  invoking.value = true
  try {
    const parsedArgs = JSON.parse(argsInput.value || '{}')
    const res = await api.invokeMcpTool(selectedTool.value.name, parsedArgs)
    invokeOutput.value = JSON.stringify(res.result, null, 2)
    store.notify(`MCP Tool ${selectedTool.value.name} 执行成功`, 'success')
    store.refreshOverview()
  } catch (e) {
    invokeOutput.value = `Error: ${e}`
    store.notify(String(e), 'error')
  } finally {
    invoking.value = false
  }
}

const prettyParams = computed(() =>
  selectedTool.value ? JSON.stringify(selectedTool.value.parameters, null, 2) : '{}',
)
</script>

<template>
  <div class="space-y-6">
    <!-- MCP Config Banner -->
    <section class="glass-panel p-6 space-y-4">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <div class="flex items-center gap-2">
            <Bot class="w-5 h-5 text-violet-400" />
            <h1 class="text-xl font-bold text-white">MCP Agent 生态中心（Model Context Protocol）</h1>
          </div>
          <p class="text-xs text-slate-400 mt-1">
            将下方 JSON 复制进 Claude Desktop、Cursor、Windsurf 或 Dify，AI 即可直接用自然语言接管本地短视频全流程。
          </p>
        </div>
        <button class="btn-primary text-xs shrink-0" @click="copyConfig">
          <Check v-if="copied" class="w-4 h-4" />
          <Copy v-else class="w-4 h-4" />
          {{ copied ? '已复制 MCP 配置' : '一键复制 Claude / Cursor 配置' }}
        </button>
      </div>

      <pre class="p-4 rounded-xl bg-canvas border border-border/80 font-mono text-xs text-cyan-300 overflow-x-auto leading-relaxed">{{ configJson }}</pre>
    </section>

    <!-- Interactive MCP Playground -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <section class="glass-panel p-5 lg:col-span-5 space-y-3">
        <h2 class="font-semibold text-sm text-white">内置 MCP Tools（{{ tools.length }} 个）</h2>
        <div class="space-y-2">
          <button
            v-for="tool in tools"
            :key="tool.name"
            class="w-full text-left p-3.5 rounded-xl border transition-all"
            :class="
              selectedTool?.name === tool.name
                ? 'bg-violet-600/20 border-violet-500/60 text-white'
                : 'bg-canvas/70 border-border/60 text-slate-300 hover:border-slate-600'
            "
            @click="selectTool(tool)"
          >
            <div class="font-mono text-xs font-semibold text-cyan-300">{{ tool.name }}</div>
            <div class="text-xs text-slate-400 mt-1 leading-relaxed">{{ tool.description }}</div>
          </button>
        </div>
      </section>

      <section class="glass-panel p-5 lg:col-span-7 space-y-4">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2">
            <Terminal class="w-4 h-4 text-emerald-400" />
            <h2 class="font-semibold text-sm text-white">在线 MCP Tool 实时调试台</h2>
          </div>
          <button class="btn-primary !py-1.5 !px-4 text-xs" :disabled="!selectedTool || invoking" @click="runTool">
            <Play class="w-3.5 h-3.5" />
            {{ invoking ? '执行中...' : '运行 Tool' }}
          </button>
        </div>

        <div v-if="selectedTool" class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <label class="text-xs text-slate-400 block mb-1">输入参数（JSON）</label>
              <textarea v-model="argsInput" rows="7" class="input-field font-mono text-xs" />
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">JSON Schema 规范</label>
              <pre class="h-[164px] p-3 rounded-xl bg-canvas/85 border border-border/70 font-mono text-[11px] text-slate-400 overflow-auto">{{ prettyParams }}</pre>
            </div>
          </div>

          <div>
            <label class="text-xs text-slate-400 block mb-1">Tool 返回结果</label>
            <pre class="min-h-[180px] max-h-[340px] p-4 rounded-xl bg-canvas border border-border/80 font-mono text-xs text-emerald-300 overflow-auto whitespace-pre-wrap">{{ invokeOutput || '// 点击右上角「运行 Tool」立即在本地执行该 MCP 能力' }}</pre>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
