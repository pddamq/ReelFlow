export type Locale = 'zh' | 'en'

export const messages: Record<Locale, Record<string, string>> = {
  zh: {
    brandSubtitle: '本地 AI 短视频工作台 & MCP',
    navDashboard: '工作台总览',
    navStudio: '素材解析库',
    navAI: 'AI 爆款拆解',
    navLive: '直播与高光切片',
    navPublish: '多平台分发',
    navMcp: 'MCP Agent 中心',
    navSettings: '系统设置',
    wsConnected: '实时事件已连接',
    wsOffline: '重连中',
    taskCenter: '实时任务',
    apiDocs: 'API 文档',
    localFirstBadge: 'Local-First · Apache-2.0',
  },
  en: {
    brandSubtitle: 'Local-First AI Studio & MCP',
    navDashboard: 'Overview',
    navStudio: 'Media Studio',
    navAI: 'AI Viral Lab',
    navLive: 'Live & Auto-Clip',
    navPublish: 'Multi-Publish',
    navMcp: 'MCP Agent Hub',
    navSettings: 'Settings',
    wsConnected: 'Realtime Live',
    wsOffline: 'Reconnecting',
    taskCenter: 'Tasks',
    apiDocs: 'Swagger Docs',
    localFirstBadge: 'Local-First · Apache-2.0',
  },
}
