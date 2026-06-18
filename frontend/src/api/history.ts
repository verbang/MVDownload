// 历史记录 API 客户端

import { api } from './client'
import type { HistoryItem, HistoryDetail } from '../types/api'

/** 获取搜索历史列表 */
export async function getHistory(): Promise<HistoryItem[]> {
  return api.get<HistoryItem[]>('/history/searches')
}

/** 获取搜索历史详情（含资源列表） */
export async function getHistoryDetail(sessionId: string): Promise<HistoryDetail> {
  return api.get<HistoryDetail>(`/history/searches/${sessionId}`)
}

/** 删除搜索历史 */
export async function deleteHistory(sessionId: string): Promise<void> {
  return api.delete<void>(`/history/searches/${sessionId}`)
}
