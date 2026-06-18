// API 类型定义

export interface ApiResponse<T = any> {
  data?: T
  error?: {
    code: string
    message: string
    detail?: string
  }
}

// 资源站信息
export interface ProviderInfo {
  key: string
  name: string
  desc: string
}

export interface Setting {
  key: string
  value: string | null
  is_secret: boolean
  updated_at: string
  value_preview?: string
}

// 资源标签
export interface ResourceTags {
  quality: string | null
  source: string | null
  codec: string | null
  hdr: string | null
  subtitle: string | null
  audio: string | null
}

// 评分明细
export interface ScoreBreakdown {
  match: number
  quality: number
  subtitle_audio: number
  health: number
  provider: number
}

// 评分理由
export interface ScoreReasons {
  match: string[]
  quality: string[]
  subtitle_audio: string[]
  health: string[]
  provider: string[]
}

// 资源项
export interface Resource {
  id?: string
  title: string
  magnet_uri: string
  info_hash: string
  size_bytes: number | null
  seeders: number | null
  files: string[] | null
  published_at: string | null
  detail_url: string | null
  tags: ResourceTags
  score_total: number
  score_breakdown: ScoreBreakdown
  score_reasons: ScoreReasons
  match_group: 'primary' | 'possible' | 'rejected'
}

// 影片候选
export interface MovieCandidate {
  tmdb_id: number
  title: string
  localized_title: string | null
  year: number | null
  poster_url: string | null
  confidence: number
  reason: string
}

// 影片识别响应
export interface IdentifyResponse {
  candidates: MovieCandidate[]
  recommended_tmdb_id: number | null
}

// 搜索结果
export interface SearchResult {
  session_id: string
  status: string
  movie: {
    tmdb_id: number
    title: string
    localized_title: string | null
    year: number | null
  }
  keywords: string[]
  resources: {
    primary: Resource[]
    possible: Resource[]
  }
}

// 搜索历史项
export interface HistoryItem {
  session_id: string
  query_title: string
  query_year: number | null
  movie_title: string
  resource_count: number
  primary_count: number
  possible_count: number
  has_download: boolean
  created_at: string
}

// 下载任务
export interface DownloadTask {
  task_id: string
  resource_id: string
  movie_id: string | null
  provider: string
  provider_task_id: string | null
  save_dir: string | null
  status: 'submitted' | 'downloading' | 'completed' | 'failed' | 'unknown'
  progress: number
  file_name: string | null
  size_bytes: number | null
  error_message: string | null
  created_at: string
  updated_at: string
  completed_at: string | null
}

// 搜索历史详情（包含资源列表）
export interface HistoryDetail {
  session_id: string
  query_title: string
  query_year: number | null
  movie: {
    tmdb_id: number
    title: string
    localized_title: string | null
    year: number | null
    poster_url: string | null
  } | null
  keywords: string[]
  resources: {
    primary: Resource[]
    possible: Resource[]
  }
  created_at: string
}
