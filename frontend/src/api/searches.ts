import { api } from './client'
import type { SearchResult, ProviderInfo } from '../types/api'

// 获取可用资源站列表
export async function getProviders(): Promise<ProviderInfo[]> {
  return api.get<ProviderInfo[]>('/searches/providers')
}

// 创建搜索
export async function createSearch(
  query_title: string,
  query_year?: number,
  tmdb_id?: number,
  provider_keys?: string[]
): Promise<SearchResult> {
  return api.post<SearchResult>('/searches', { query_title, query_year, tmdb_id, provider_keys })
}

// 获取搜索结果
export async function getSearch(session_id: string): Promise<SearchResult> {
  return api.get<SearchResult>(`/searches/${session_id}`)
}
