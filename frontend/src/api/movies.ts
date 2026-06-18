import { api } from './client'
import type { IdentifyResponse } from '../types/api'

// 识别影片
export async function identifyMovie(title: string, year?: number): Promise<IdentifyResponse> {
  return api.post<IdentifyResponse>('/movies/identify', { title, year })
}
