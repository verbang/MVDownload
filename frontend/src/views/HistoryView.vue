<script setup lang="ts">
// 搜索历史页面

import { ref, onMounted } from 'vue'
import type { HistoryItem, HistoryDetail } from '../types/api'
import { getHistory, getHistoryDetail, deleteHistory } from '../api/history'
import { formatTime, formatSize } from '../utils/format'

// 历史列表
const historyList = ref<HistoryItem[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

// 展开详情相关状态
const expandedId = ref<string | null>(null)
const detailLoading = ref(false)
const detailData = ref<HistoryDetail | null>(null)
const detailError = ref<string | null>(null)

// 删除确认
const confirmingDeleteId = ref<string | null>(null)

/** 获取历史列表 */
async function fetchHistory() {
  loading.value = true
  error.value = null
  try {
    historyList.value = await getHistory()
  } catch (e: any) {
    error.value = e.message || '获取搜索历史失败'
  } finally {
    loading.value = false
  }
}

/** 展开/收起详情 */
async function toggleDetail(sessionId: string) {
  // 如果点击已展开的，收起
  if (expandedId.value === sessionId) {
    expandedId.value = null
    detailData.value = null
    return
  }

  expandedId.value = sessionId
  detailLoading.value = true
  detailError.value = null
  detailData.value = null

  try {
    detailData.value = await getHistoryDetail(sessionId)
  } catch (e: any) {
    detailError.value = e.message || '获取详情失败'
  } finally {
    detailLoading.value = false
  }
}

/** 确认删除 */
function confirmDelete(sessionId: string) {
  confirmingDeleteId.value = sessionId
}

/** 取消删除 */
function cancelDelete() {
  confirmingDeleteId.value = null
}

/** 执行删除 */
async function handleDelete(sessionId: string) {
  try {
    await deleteHistory(sessionId)
    // 从列表中移除
    historyList.value = historyList.value.filter(h => h.session_id !== sessionId)
    // 如果正在查看被删除项的详情，收起
    if (expandedId.value === sessionId) {
      expandedId.value = null
      detailData.value = null
    }
  } catch (e: any) {
    error.value = e.message || '删除失败'
  } finally {
    confirmingDeleteId.value = null
  }
}

/** 格式化资源数量显示 */
function formatResourceCount(item: HistoryItem): string {
  return `主列表 ${item.primary_count} 个 / 可能相关 ${item.possible_count} 个`
}

onMounted(() => {
  fetchHistory()
})
</script>

<template>
  <div class="page-wrap">
    <h2 class="text-xl font-bold text-txt-primary mb-5">搜索历史</h2>

    <!-- 错误提示 -->
    <div v-if="error" class="soft-alert bg-red-50 border-red-200 text-red-600 mb-4">
      {{ error }}
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="soft-card-compact p-6">
      <p class="text-txt-muted text-center py-8">加载中...</p>
    </div>

    <!-- 空状态 -->
    <div v-else-if="historyList.length === 0" class="soft-card-compact p-6">
      <p class="text-txt-muted text-center py-8">暂无搜索历史</p>
    </div>

    <!-- 历史列表 -->
    <div v-else class="space-y-3">
      <div
        v-for="item in historyList"
        :key="item.session_id"
        class="soft-card-compact soft-card-hover p-5"
      >
        <!-- 卡片头部：影片名称 + 查询信息 -->
        <div class="flex items-start justify-between mb-3">
          <div>
            <h3 class="text-sm font-semibold text-txt-primary">{{ item.movie_title }}</h3>
            <p class="text-xs text-txt-muted mt-0.5">
              搜索关键词：{{ item.query_title }}
              <span v-if="item.query_year"> ({{ item.query_year }})</span>
            </p>
          </div>
          <div class="flex items-center gap-2">
            <span
              v-if="item.has_download"
              class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-100 text-emerald-700"
            >
              已下载
            </span>
          </div>
        </div>

        <!-- 资源统计 + 时间 -->
        <div class="flex items-center gap-3 text-[11px] text-txt-muted mb-3">
          <span>{{ formatResourceCount(item) }}</span>
          <span class="text-line">|</span>
          <span class="font-mono">{{ formatTime(item.created_at) }}</span>
        </div>

        <!-- 操作按钮 -->
        <div class="flex items-center gap-2">
          <button
            @click="toggleDetail(item.session_id)"
            class="soft-button-primary px-3 py-1.5 text-xs rounded-lg"
          >
            {{ expandedId === item.session_id ? '收起详情' : '查看详情' }}
          </button>

          <!-- 删除按钮（未确认状态） -->
          <template v-if="confirmingDeleteId !== item.session_id">
            <button
              @click="confirmDelete(item.session_id)"
              class="soft-button-subtle px-3 py-1.5 text-xs"
            >
              删除
            </button>
          </template>

          <!-- 删除确认 -->
          <template v-else>
            <span class="text-xs text-red-500">确认删除？</span>
            <button
              @click="handleDelete(item.session_id)"
              class="btn-press px-3 py-1.5 bg-red-500 hover:bg-red-600 text-white text-xs font-medium rounded-lg transition-colors"
            >
              确认
            </button>
            <button
              @click="cancelDelete"
              class="soft-button-subtle px-3 py-1.5 text-xs"
            >
              取消
            </button>
          </template>
        </div>

        <!-- 展开的详情区域 -->
        <div v-if="expandedId === item.session_id" class="mt-4 pt-4 border-t border-line-light">
          <!-- 详情加载中 -->
          <div v-if="detailLoading" class="text-center py-4 text-txt-muted">
            加载详情中...
          </div>

          <!-- 详情错误 -->
          <div v-else-if="detailError" class="text-red-600 text-sm">
            {{ detailError }}
          </div>

          <!-- 详情内容 -->
          <div v-else-if="detailData">
            <!-- 电影信息 -->
            <div v-if="detailData.movie" class="flex gap-4 mb-4">
              <img
                v-if="detailData.movie.poster_url"
                :src="detailData.movie.poster_url"
                :alt="detailData.movie.title"
                class="w-16 h-24 object-cover rounded-lg bg-surface-page"
              />
              <div>
                <h4 class="font-medium text-sm text-txt-primary">{{ detailData.movie.title }}</h4>
                <p v-if="detailData.movie.localized_title" class="text-xs text-txt-muted">
                  {{ detailData.movie.localized_title }}
                </p>
                <p v-if="detailData.movie.year" class="text-xs text-txt-faint mt-0.5">
                  {{ detailData.movie.year }} 年
                </p>
                <p v-if="detailData.keywords.length > 0" class="text-xs text-txt-faint mt-1">
                  关键词：{{ detailData.keywords.join(', ') }}
                </p>
              </div>
            </div>

            <!-- 主要资源列表 -->
            <div v-if="detailData.resources.primary.length > 0" class="mb-4">
              <h5 class="text-xs font-medium text-txt-secondary mb-2">
                主要资源 ({{ detailData.resources.primary.length }})
              </h5>
              <div class="space-y-1.5">
                <div
                  v-for="(res, idx) in detailData.resources.primary"
                  :key="idx"
                  class="bg-surface-page rounded-lg border border-line-light p-3 text-xs"
                >
                  <p class="font-medium text-txt-secondary break-all">{{ res.title }}</p>
                  <div class="flex flex-wrap gap-3 mt-1 text-txt-faint">
                    <span v-if="res.size_bytes" class="font-mono">{{ formatSize(res.size_bytes) }}</span>
                    <span v-if="res.seeders !== null">做种：{{ res.seeders }}</span>
                    <span v-if="res.tags.quality && res.tags.quality !== 'unknown'">
                      {{ res.tags.quality }}
                    </span>
                    <span v-if="res.tags.source && res.tags.source !== 'unknown'">
                      {{ res.tags.source }}
                    </span>
                    <span v-if="res.tags.codec && res.tags.codec !== 'unknown'">
                      {{ res.tags.codec }}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <!-- 可能相关资源列表 -->
            <div v-if="detailData.resources.possible.length > 0">
              <h5 class="text-xs font-medium text-txt-secondary mb-2">
                可能相关 ({{ detailData.resources.possible.length }})
              </h5>
              <div class="space-y-1.5">
                <div
                  v-for="(res, idx) in detailData.resources.possible"
                  :key="idx"
                  class="bg-surface-page rounded-lg border border-line-light p-3 text-xs"
                >
                  <p class="font-medium text-txt-secondary break-all">{{ res.title }}</p>
                  <div class="flex flex-wrap gap-3 mt-1 text-txt-faint">
                    <span v-if="res.size_bytes" class="font-mono">{{ formatSize(res.size_bytes) }}</span>
                    <span v-if="res.seeders !== null">做种：{{ res.seeders }}</span>
                    <span v-if="res.tags.quality && res.tags.quality !== 'unknown'">
                      {{ res.tags.quality }}
                    </span>
                    <span v-if="res.tags.source && res.tags.source !== 'unknown'">
                      {{ res.tags.source }}
                    </span>
                    <span v-if="res.tags.codec && res.tags.codec !== 'unknown'">
                      {{ res.tags.codec }}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <!-- 无资源 -->
            <p
              v-if="detailData.resources.primary.length === 0 && detailData.resources.possible.length === 0"
              class="text-txt-faint text-xs"
            >
              无资源记录
            </p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
