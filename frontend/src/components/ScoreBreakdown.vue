<script setup lang="ts">
// 评分明细组件
import type { ScoreBreakdown as ScoreBreakdownType, ScoreReasons } from '../types/api'

defineProps<{
  breakdown: ScoreBreakdownType
  reasons: ScoreReasons
}>()

// 评分维度配置（标签、权重、对应的 key）
const dimensions = [
  { key: 'match' as const, label: '匹配度', weight: 30 },
  { key: 'quality' as const, label: '质量', weight: 30 },
  { key: 'subtitle_audio' as const, label: '字幕/音轨', weight: 20 },
  { key: 'health' as const, label: '健康度', weight: 10 },
  { key: 'provider' as const, label: '来源', weight: 10 },
]

// 根据分数返回颜色
function getBarColor(score: number): string {
  if (score >= 70) return 'bg-emerald-500'
  if (score >= 40) return 'bg-amber-500'
  return 'bg-red-500'
}
</script>

<template>
  <div class="space-y-2">
    <div v-for="dim in dimensions" :key="dim.key" class="space-y-1">
      <!-- 维度名 + 进度条 + 分数 -->
      <div class="flex items-center gap-3">
        <span class="text-[11px] text-txt-muted w-16 shrink-0">
          {{ dim.label }}
          <span class="text-txt-faint">({{ dim.weight }}%)</span>
        </span>
        <div class="flex-1 h-1.5 bg-surface-page rounded-full overflow-hidden">
          <div
            class="h-full rounded-full transition-all"
            :class="getBarColor(breakdown[dim.key])"
            :style="{ width: `${breakdown[dim.key]}%` }"
          ></div>
        </div>
        <span class="text-[11px] font-medium text-txt-secondary w-6 text-right font-mono">{{ breakdown[dim.key] }}</span>
      </div>
      <!-- 评分理由 -->
      <div
        v-if="reasons[dim.key]?.length"
        class="ml-[5.75rem] text-[11px] text-txt-muted space-y-0.5"
      >
        <p v-for="(reason, i) in reasons[dim.key]" :key="i" class="flex items-start gap-1">
          <span class="text-txt-faint">-</span>
          <span>{{ reason }}</span>
        </p>
      </div>
    </div>
  </div>
</template>
