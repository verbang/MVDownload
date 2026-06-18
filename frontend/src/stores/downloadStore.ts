// 下载任务状态管理

import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { DownloadTask } from '../types/api'
import { getDownloadTasks, refreshDownloadTask, deleteDownloadTask } from '../api/downloads'

export const useDownloadStore = defineStore('download', () => {
  const tasks = ref<DownloadTask[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  /** 获取所有下载任务 */
  async function fetchTasks() {
    loading.value = true
    error.value = null
    try {
      tasks.value = await getDownloadTasks()
    } catch (e: any) {
      error.value = e.message || '获取下载任务失败'
    } finally {
      loading.value = false
    }
  }

  /** 刷新单个任务状态 */
  async function refreshTask(taskId: string) {
    try {
      const updated = await refreshDownloadTask(taskId)
      const index = tasks.value.findIndex(t => t.task_id === taskId)
      if (index !== -1) {
        tasks.value[index] = updated
      }
    } catch (e: any) {
      error.value = e.message || '刷新任务状态失败'
    }
  }

  /** 删除任务 */
  async function removeTask(taskId: string) {
    try {
      await deleteDownloadTask(taskId)
      tasks.value = tasks.value.filter(t => t.task_id !== taskId)
    } catch (e: any) {
      error.value = e.message || '删除任务失败'
    }
  }

  return { tasks, loading, error, fetchTasks, refreshTask, removeTask }
})
