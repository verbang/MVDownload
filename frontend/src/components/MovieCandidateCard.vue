<script setup lang="ts">
// 影片候选卡片
import type { MovieCandidate } from '../types/api'

defineProps<{
  candidate: MovieCandidate
  selected?: boolean
}>()

const emit = defineEmits<{
  select: [candidate: MovieCandidate]
}>()

// 根据置信度返回颜色类
function getConfidenceColor(confidence: number): string {
  if (confidence >= 80) return 'bg-emerald-100 text-emerald-700'
  if (confidence >= 50) return 'bg-amber-100 text-amber-700'
  return 'bg-amber-100 text-amber-700'
}

// 海报占位图
const placeholderPoster = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="80" height="120" viewBox="0 0 80 120">' +
  '<rect fill="%23e8e6e1" width="80" height="120"/>' +
  '<text x="50%" y="50%" fill="%23aa" text-anchor="middle" dy=".3em" font-size="12">No Image</text>' +
  '</svg>'
)
</script>

<template>
  <div
    class="rounded-xl border-2 p-4 cursor-pointer transition-all group candidate-card shadow-[0_1px_0_rgba(44,43,40,0.03)]"
    :class="selected ? 'border-btn-dark bg-surface-page' : 'border-line bg-surface-card hover:border-txt-muted hover:bg-surface-cardHover hover:shadow-[0_8px_24px_rgba(44,43,40,0.06)]'"
    @click="emit('select', candidate)"
  >
    <div class="flex gap-3">
      <!-- 海报 -->
      <img
        :src="candidate.poster_url || placeholderPoster"
        :alt="candidate.title"
        class="w-16 h-24 object-cover rounded-lg flex-shrink-0 bg-surface-page"
        @error="($event.target as HTMLImageElement).src = placeholderPoster"
      />

      <!-- 信息区 -->
      <div class="flex-1 min-w-0">
        <!-- 标题 -->
        <h3 class="text-sm font-semibold text-txt-primary truncate">{{ candidate.title }}</h3>
        <p
          v-if="candidate.localized_title"
          class="text-xs text-txt-muted mt-0.5"
        >
          {{ candidate.localized_title }}
        </p>

        <!-- 年份 -->
        <p v-if="candidate.year" class="text-xs text-txt-faint">
          {{ candidate.year }} 年
        </p>

        <!-- 置信度 -->
        <span
          class="inline-block mt-1.5 px-2 py-0.5 text-[10px] font-medium rounded-full"
          :class="getConfidenceColor(candidate.confidence)"
        >
          置信度 {{ candidate.confidence }}%
        </span>

        <!-- 匹配理由 -->
        <p class="text-[11px] text-txt-muted mt-1.5 line-clamp-2">{{ candidate.reason }}</p>
      </div>
    </div>
  </div>
</template>
