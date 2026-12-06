import { createRouter, createWebHistory } from 'vue-router'

import DashboardView from '@/views/DashboardView.vue'
import DouyinCliView from '@/views/DouyinCliView.vue'
import StudioView from '@/views/StudioView.vue'
import AIWorkbenchView from '@/views/AIWorkbenchView.vue'
import LiveClipView from '@/views/LiveClipView.vue'
import PublishView from '@/views/PublishView.vue'
import McpHubView from '@/views/McpHubView.vue'
import SettingsView from '@/views/SettingsView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'dashboard', component: DashboardView },
    { path: '/douyin-cli', name: 'douyin-cli', component: DouyinCliView },
    { path: '/studio', name: 'studio', component: StudioView },
    { path: '/ai', name: 'ai', component: AIWorkbenchView },
    { path: '/live', name: 'live', component: LiveClipView },
    { path: '/publish', name: 'publish', component: PublishView },
    { path: '/mcp', name: 'mcp', component: McpHubView },
    { path: '/settings', name: 'settings', component: SettingsView },
  ],
})
