<script setup lang="ts">
// 下载任务页面

import { ref, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useDownloadStore } from '../stores/downloadStore'
import { formatSize, formatTime } from '../utils/format'

const store = useDownloadStore()
const { tasks, loading, error } = storeToRefs(store)

// 删除确认状态
const confirmingDeleteId = ref<string | null>(null)

/** 状态标签颜色映射 */
function statusColor(status: string): string {
  switch (status) {
    case 'submitted':
      return 'bg-blue-100 text-blue-700'
    case 'downloading':
      return 'bg-amber-100 text-amber-700'
    case 'completed':
      return 'bg-emerald-100 text-emerald-700'
    case 'failed':
      return 'bg-red-100 text-red-700'
    default:
      return 'bg-surface-page text-txt-muted'
  }
}

/** 状态中文名称 */
function statusLabel(status: string): string {
  switch (status) {
    case 'submitted':
      return '已提交'
    case 'downloading':
      return '下载中'
    case 'completed':
      return '已完成'
    case 'failed':
      return '失败'
    default:
      return '未知'
  }
}

/** 显示的任务名称 */
function taskName(task: { file_name: string | null; resource_id: string }): string {
  return task.file_name || task.resource_id
}

/** 确认删除 */
function confirmDelete(taskId: string) {
  confirmingDeleteId.value = taskId
}

/** 取消删除 */
function cancelDelete() {
  confirmingDeleteId.value = null
}

/** 执行删除 */
async function handleDelete(taskId: string) {
  await store.removeTask(taskId)
  confirmingDeleteId.value = null
}

/** 刷新单个任务 */
async function handleRefresh(taskId: string) {
  await store.refreshTask(taskId)
}

onMounted(() => {
  store.fetchTasks()
})
</script>

<template>
  <div class="page-wrap">
    <h2 class="text-xl font-bold text-txt-primary mb-5">下载任务</h2>

    <!-- 错误提示 -->
    <div v-if="error" class="soft-alert bg-red-50 border-red-200 text-red-600 mb-4">
      {{ error }}
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="soft-card-compact p-6">
      <p class="text-txt-muted text-center py-8">加载中...</p>
    </div>

    <!-- 空状态 -->
    <div v-else-if="tasks.length === 0" class="soft-card-compact p-6">
      <p class="text-txt-muted text-center py-8">暂无下载任务</p>
    </div>

    <!-- 任务列表 -->
    <div v-else class="space-y-3">
      <div
        v-for="task in tasks"
        :key="task.task_id"
        class="soft-card-compact soft-card-hover p-5"
      >
        <!-- 卡片头部：任务名称 + 状态标签 -->
        <div class="flex items-start justify-between mb-3">
          <h3 class="text-sm font-medium text-txt-primary break-all pr-4">
            {{ taskName(task) }}
          </h3>
          <span
            :class="['inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium', statusColor(task.status)]"
          >
            {{ statusLabel(task.status) }}
          </span>
        </div>

        <!-- 进度条（downloading 状态时显示） -->
        <div v-if="task.status === 'downloading'" class="mb-3">
          <div class="flex items-center justify-between text-[11px] text-txt-muted mb-1">
            <span>下载进度</span>
            <span class="font-mono">{{ (task.progress * 100).toFixed(1) }}%</span>
          </div>
          <div class="w-full bg-surface-inset rounded-full h-1.5">
            <div
              class="bg-amber-400 h-1.5 rounded-full progress-bar"
              :style="{ width: (task.progress * 100) + '%' }"
            ></div>
          </div>
        </div>

        <!-- 任务信息 -->
        <div class="flex flex-wrap gap-x-5 gap-y-1 text-[11px] text-txt-muted mb-3">
          <span>大小：<span class="font-mono">{{ formatSize(task.size_bytes) }}</span></span>
          <span>创建：<span class="font-mono">{{ formatTime(task.created_at) }}</span></span>
          <span>更新：<span class="font-mono">{{ formatTime(task.updated_at) }}</span></span>
          <span v-if="task.completed_at">完成：<span class="font-mono">{{ formatTime(task.completed_at) }}</span></span>
        </div>

        <!-- 保存目录 -->
        <p v-if="task.save_dir" class="text-[11px] text-txt-faint mb-3">
          保存目录：{{ task.save_dir }}
        </p>

        <!-- 错误信息（failed 状态时显示） -->
        <div v-if="task.status === 'failed' && task.error_message" class="bg-red-50 border border-red-200 text-red-600 px-3 py-2 rounded text-sm mb-3">
          错误：{{ task.error_message }}
        </div>

        <!-- 操作按钮 -->
        <div class="flex items-center gap-2">
          <button
            @click="handleRefresh(task.task_id)"
          class="soft-button-primary px-3 py-1.5 text-xs rounded-lg"
          >
            刷新状态
          </button>

          <!-- 删除按钮（未确认状态） -->
          <template v-if="confirmingDeleteId !== task.task_id">
            <button
              @click="confirmDelete(task.task_id)"
              class="soft-button-subtle px-3 py-1.5 text-xs"
            >
              删除
            </button>
          </template>

          <!-- 删除确认 -->
          <template v-else>
            <span class="text-xs text-red-500">确认删除？</span>
            <button
              @click="handleDelete(task.task_id)"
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
      </div>
    </div>
  </div>
</template>
