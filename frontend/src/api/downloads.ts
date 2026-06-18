// 下载任务 API 客户端

import { api } from './client'
import type { DownloadTask } from '../types/api'

/** 获取所有下载任务 */
export async function getDownloadTasks(): Promise<DownloadTask[]> {
  return api.get<DownloadTask[]>('/downloads')
}

/** 获取单个下载任务详情 */
export async function getDownloadTask(taskId: string): Promise<DownloadTask> {
  return api.get<DownloadTask>(`/downloads/${taskId}`)
}

/** 刷新下载任务状态 */
export async function refreshDownloadTask(taskId: string): Promise<DownloadTask> {
  return api.post<DownloadTask>(`/downloads/${taskId}/refresh`, {})
}

/** 删除下载任务 */
export async function deleteDownloadTask(taskId: string): Promise<void> {
  return api.delete<void>(`/downloads/${taskId}`)
}
