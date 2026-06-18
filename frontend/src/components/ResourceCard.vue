<script setup lang="ts">
// 资源卡片
import { ref } from 'vue'
import type { Resource } from '../types/api'
import ScoreBreakdown from './ScoreBreakdown.vue'

defineProps<{
  resource: Resource
}>()

const emit = defineEmits<{
  download: [resource: Resource]
}>()

// 是否展开评分明细
const showBreakdown = ref(false)

// 格式化文件大小
function formatSize(bytes: number | null): string {
  if (bytes === null || bytes === undefined) return '未知'
  if (bytes >= 1024 * 1024 * 1024) {
    return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB'
  }
  if (bytes >= 1024 * 1024) {
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }
  if (bytes >= 1024) {
    return (bytes / 1024).toFixed(1) + ' KB'
  }
  return bytes + ' B'
}

// 根据分数返回颜色
function getScoreColor(score: number): string {
  if (score >= 70) return 'text-emerald-600'
  if (score >= 40) return 'text-amber-600'
  return 'text-red-600'
}

// 标签颜色映射
const tagColors: Record<string, string> = {
  quality: 'tag-quality',
  source: 'tag-source',
  codec: 'tag-codec',
  hdr: 'tag-hdr',
  subtitle: 'tag-subtitle',
  audio: 'tag-audio',
}

// 获取所有非空标签
function getTags(resource: Resource): { key: string; label: string; value: string }[] {
  const tags = resource.tags
  if (!tags) return []
  const result: { key: string; label: string; value: string }[] = []
  const labelMap: Record<string, string> = {
    quality: '画质',
    source: '来源',
    codec: '编码',
    hdr: 'HDR',
    subtitle: '字幕',
    audio: '音轨',
  }
  for (const [key, value] of Object.entries(tags)) {
    if (value) {
      result.push({ key, label: labelMap[key] || key, value })
    }
  }
  return result
}
</script>

<template>
  <div class="soft-card-compact soft-card-hover px-5 py-4 group">
    <div class="flex items-center gap-4">
      <!-- 主信息区 -->
      <div class="flex-1 min-w-0">
        <!-- 标题 -->
        <h4 class="text-[13px] font-medium text-txt-secondary group-hover:text-txt-primary transition-colors truncate" :title="resource.title">
          {{ resource.title }}
        </h4>

        <!-- 标签 -->
        <div v-if="getTags(resource).length" class="flex flex-wrap items-center gap-1.5 mt-2">
          <span
            v-for="tag in getTags(resource)"
            :key="tag.key"
            class="px-1.5 py-0.5 text-[10px] rounded font-medium"
            :class="tagColors[tag.key] || 'bg-surface-page text-txt-muted'"
          >
            {{ tag.value }}
          </span>
          <span class="text-line text-[10px] mx-0.5">·</span>
          <span class="text-txt-muted text-[11px] font-mono">{{ formatSize(resource.size_bytes) }}</span>
          <span v-if="resource.seeders !== null" class="text-line text-[10px] mx-0.5">·</span>
          <span v-if="resource.seeders !== null" class="text-emerald-600 text-[11px] flex items-center gap-0.5">
            <svg class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
              <path d="M10 3a1 1 0 011 1v5h5a1 1 0 110 2h-5v5a1 1 0 11-2 0v-5H4a1 1 0 110-2h5V4a1 1 0 011-1z"/>
            </svg>
            {{ resource.seeders }}
          </span>
        </div>
      </div>

      <!-- 右侧：分数 + 操作 -->
      <div class="flex items-center gap-3 shrink-0">
        <!-- 综合分 -->
        <span class="text-xl font-semibold font-mono" :class="getScoreColor(resource.score_total)">
          {{ resource.score_total }}
        </span>

        <!-- 操作按钮 -->
        <button
          class="soft-button-primary px-3.5 py-2 text-xs rounded-lg"
          @click.stop="emit('download', resource)"
        >
          下载
        </button>
      </div>
    </div>

    <!-- 评分明细展开区 -->
    <div
      v-if="showBreakdown"
      class="mt-3 pt-3 border-t border-line-light"
    >
      <ScoreBreakdown
        :breakdown="resource.score_breakdown"
        :reasons="resource.score_reasons"
      />
    </div>

    <!-- 资源出处 -->
    <div v-if="resource.detail_url" class="mt-2">
      <a
        :href="resource.detail_url"
        target="_blank"
        rel="noopener noreferrer"
        class="text-[11px] text-txt-faint hover:text-txt-secondary transition-colors"
      >
        资源出处 ↗
      </a>
    </div>

    <!-- 评分详情按钮 -->
    <div class="mt-2">
      <button
        class="btn-press text-[11px] text-txt-faint hover:text-txt-secondary transition-colors"
        @click.stop="showBreakdown = !showBreakdown"
      >
        {{ showBreakdown ? '收起详情 ▾' : '评分详情 ▸' }}
      </button>
    </div>
  </div>
</template>
