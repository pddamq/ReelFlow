<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { FolderOpen, Save, Shield, Sparkles } from 'lucide-vue-next'
import { api } from '@/api/client'
import { useAppStore } from '@/stores/app'

const store = useAppStore()
const presets = ref<Array<{ id: string; label: string; base_url: string; model: string }>>([])
const dataDir = ref('')
const saving = ref(false)

const form = reactive<Record<string, any>>({
  llm_provider: 'deepseek',
  llm_base_url: 'https://api.deepseek.com/v1',
  llm_api_key: '',
  llm_model: 'deepseek-chat',
  whisper_mode: 'auto',
  whisper_model: 'small',
  whisper_device: 'auto',
  whisper_api_base_url: '',
  whisper_api_key: '',
  parser_api_url: '',
  parser_timeout: 30,
  douyin_cli_path: '',
  douyin_cli_config_dir: '',
  douyin_cli_safe_mode: true,
  douyin_client_key: '',
  douyin_client_secret: '',
  douyin_redirect_uri: 'http://127.0.0.1:8000/api/v1/publish/douyin/oauth/callback',
  publisher_headless: true,
})

onMounted(async () => {
  const res = await api.getSettings()
  presets.value = res.presets
  dataDir.value = res.data_dir
  Object.keys(form).forEach((k) => {
    if (res.values[k] !== undefined && res.values[k] !== null) {
      form[k] = res.values[k]
    }
  })
})

function applyPreset(p: { id: string; base_url: string; model: string }) {
  form.llm_provider = p.id
  form.llm_base_url = p.base_url
  form.llm_model = p.model
}

async function saveSettings() {
  saving.value = true
  try {
    const res = await api.updateSettings({ ...form })
    Object.keys(form).forEach((k) => {
      if (res.values[k] !== undefined) form[k] = res.values[k]
    })
    store.notify('系统配置已热更新并持久化到本地 SQLite，无需重启服务！', 'success')
    store.refreshOverview()
  } catch (e) {
    store.notify(`保存失败: ${e}`, 'error')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="space-y-6">
    <section class="glass-panel p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-xl font-bold text-white">系统与引擎设置（实时生效）</h1>
        <p class="text-xs text-slate-400 mt-1 flex items-center gap-1.5">
          <FolderOpen class="w-3.5 h-3.5 text-cyan-400" />
          本地数据目录：<span class="font-mono text-slate-300">{{ dataDir }}</span>
        </p>
      </div>
      <button class="btn-primary" :disabled="saving" @click="saveSettings">
        <Save class="w-4 h-4" />
        {{ saving ? '保存中...' : '保存全部设置' }}
      </button>
    </section>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- LLM Provider -->
      <section class="glass-panel p-5 space-y-4">
        <div class="flex items-center gap-2">
          <Sparkles class="w-4 h-4 text-violet-400" />
          <h2 class="font-semibold text-white">大语言模型（OpenAI 兼容接口）</h2>
        </div>

        <div class="flex flex-wrap gap-2">
          <button
            v-for="p in presets"
            :key="p.id"
            class="px-3 py-1.5 rounded-lg text-xs border transition"
            :class="
              form.llm_provider === p.id
                ? 'bg-violet-600/25 border-violet-500 text-white'
                : 'bg-canvas border-border text-slate-400 hover:text-white'
            "
            @click="applyPreset(p)"
          >
            {{ p.label }}
          </button>
        </div>

        <div class="space-y-3">
          <div>
            <label class="text-xs text-slate-400 block mb-1">API Base URL</label>
            <input v-model="form.llm_base_url" class="input-field font-mono text-xs" />
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">API Key（本地 Ollama 可留空）</label>
            <input v-model="form.llm_api_key" type="password" class="input-field font-mono text-xs" placeholder="sk-..." />
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">模型名称 (Model)</label>
            <input v-model="form.llm_model" class="input-field font-mono text-xs" />
          </div>
        </div>
      </section>

      <!-- Whisper & Parser -->
      <section class="glass-panel p-5 space-y-4">
        <h2 class="font-semibold text-white">语音转写（Whisper）& 无水印解析 Sidecar</h2>

        <div class="grid grid-cols-3 gap-3">
          <div>
            <label class="text-xs text-slate-400 block mb-1">转写模式</label>
            <select v-model="form.whisper_mode" class="input-field">
              <option value="auto">Auto 自动</option>
              <option value="faster-whisper">本地 faster-whisper</option>
              <option value="openai-api">Whisper API</option>
              <option value="mock">演示时间轴</option>
            </select>
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Whisper 模型</label>
            <select v-model="form.whisper_model" class="input-field">
              <option value="tiny">tiny</option>
              <option value="base">base</option>
              <option value="small">small</option>
              <option value="medium">medium</option>
              <option value="large-v3">large-v3</option>
            </select>
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">硬件设备</label>
            <select v-model="form.whisper_device" class="input-field">
              <option value="auto">Auto (CUDA/CPU)</option>
              <option value="cuda">CUDA GPU</option>
              <option value="cpu">CPU</option>
            </select>
          </div>
        </div>

        <div>
          <label class="text-xs text-slate-400 block mb-1">外部解析服务地址 (PARSER_API_URL)</label>
          <input
            v-model="form.parser_api_url"
            class="input-field font-mono text-xs"
            placeholder="例如：http://127.0.0.1:8080 (Douyin_TikTok_Download_API)"
          />
          <p class="text-[11px] text-slate-500 mt-1">
            使用 `docker compose --profile full up -d` 可一键挂载开源 Apache-2.0 解析容器。
          </p>
        </div>

        <div>
          <label class="text-xs text-slate-400 block mb-1">云端 Whisper API Key（可选）</label>
          <input v-model="form.whisper_api_key" type="password" class="input-field font-mono text-xs" placeholder="留空则优先使用本机 faster-whisper" />
        </div>
      </section>

      <!-- Official Douyin Open CLI (Personal Account Channel) -->
      <section class="glass-panel p-5 lg:col-span-2 space-y-4">
        <div class="flex items-center justify-between flex-wrap gap-2">
          <div class="flex items-center gap-2">
            <Shield class="w-4 h-4 text-cyan-400" />
            <h2 class="font-semibold text-white">官方抖音 CLI (`douyin-open-cli` · 个人号官方通道)</h2>
          </div>
          <label class="inline-flex items-center gap-2 text-xs text-emerald-300 cursor-pointer">
            <input v-model="form.douyin_cli_safe_mode" type="checkbox" class="accent-emerald-500" />
            启用写操作安全护栏（默认 --dry-run 预检）
          </label>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="text-xs text-slate-400 block mb-1">自定义二进制路径（留空自动探测默认安装目录与 PATH）</label>
            <input v-model="form.douyin_cli_path" class="input-field font-mono text-xs" placeholder="例如：C:\Users\...\AppData\Local\douyin-open-cli\bin\douyin-open-cli.exe" />
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">配置目录 DOUYIN_OPEN_CLI_CONFIG_DIR（可选）</label>
            <input v-model="form.douyin_cli_config_dir" class="input-field font-mono text-xs" placeholder="留空使用官方默认目录（安装后请勿随意修改）" />
          </div>
        </div>
      </section>

      <!-- Official Douyin Open Platform -->
      <section class="glass-panel p-5 lg:col-span-2 space-y-4">
        <div class="flex items-center gap-2">
          <Shield class="w-4 h-4 text-emerald-400" />
          <h2 class="font-semibold text-white">官方抖音开放平台 OpenAPI v2（合规企业号 / 蓝V模式）</h2>
        </div>
        <p class="text-xs text-slate-400">
          在 https://developer.open-douyin.com 创建企业应用后填入以下凭证，即可在「多平台分发」启用官方 OAuth 2.0 授权与合规视频上传发布。
        </p>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label class="text-xs text-slate-400 block mb-1">Client Key</label>
            <input v-model="form.douyin_client_key" class="input-field font-mono text-xs" placeholder="awxxxxxxxxxxxxxx" />
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Client Secret</label>
            <input v-model="form.douyin_client_secret" type="password" class="input-field font-mono text-xs" placeholder="请输入应用密钥" />
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">OAuth Redirect URI</label>
            <input v-model="form.douyin_redirect_uri" class="input-field font-mono text-xs" />
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
