<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status: string
}>()

const badgeClass = computed(() => {
  const s = props.status.toLowerCase()
  if (['ready', 'completed', 'connected', 'published', 'ok'].includes(s)) {
    return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
  }
  if (['running', 'recording', 'publishing', 'monitoring', 'scheduled', 'queued'].includes(s)) {
    return 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30'
  }
  if (['metadata_only', 'stopped', 'idle', 'draft', 'pending_qr'].includes(s)) {
    return 'bg-amber-500/15 text-amber-300 border-amber-500/30'
  }
  return 'bg-rose-500/15 text-rose-300 border-rose-500/30'
})
</script>

<template>
  <span
    class="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-medium border capitalize shrink-0"
    :class="badgeClass"
  >
    {{ status }}
  </span>
</template>
