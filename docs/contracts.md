# MVDownload 共享类型和字段命名约定

> 本文档定义前后端共享的类型、字段命名、状态枚举和跨模块接口。
> 所有并行开发的 agent 必须遵守这些约定。

## 1. 通用约定

### ID 格式

- 本地主键使用 UUID 字符串格式：`uuid4().hex`
- 示例：`"a1b2c3d4e5f678901234567890123456"`

### 时间格式

- 所有时间字段使用 UTC ISO 8601 字符串
- 格式：`"2024-01-01T00:00:00+00:00"`
- 前端展示时再转换为本地时间

### JSON 字段

- 数据库中的 JSON 字段保存为 UTF-8 JSON 字符串
- 字段名以 `_json` 结尾：`tags_json`、`files_json`、`raw_json`

### 敏感字段

- 敏感字段只允许保存在 `settings` 表
- 前端展示时必须脱敏
- 后端日志不得打印敏感字段

---

## 2. 数据模型

### settings

```typescript
interface Setting {
  key: string           // 配置键，主键
  value: string         // 配置值
  is_secret: boolean    // 是否敏感
  updated_at: string    // 更新时间（ISO 8601）
}
```

**配置键枚举：**

```typescript
type SettingKey =
  | 'tmdb_access_token'
  | '115_cookie'
  | 'default_save_dir'
  | 'btdigg_timeout_seconds'
  | 'search_cache_ttl_seconds'
  | 'download_refresh_interval_seconds'
```

### movies

```typescript
interface Movie {
  id: string            // 本地 ID（UUID）
  tmdb_id: number       // TMDB ID
  title: string         // TMDB 标题
  original_title: string | null  // 原名
  localized_title: string | null // 本地化标题
  year: number | null   // 年份
  poster_url: string | null      // 海报 URL
  overview: string | null        // 简介
  raw_json: string | null        // TMDB 原始响应（JSON 字符串）
  created_at: string    // 创建时间
}
```

### search_sessions

```typescript
interface SearchSession {
  id: string            // 搜索会话 ID（UUID）
  query_title: string   // 用户输入片名
  query_year: number | null  // 用户输入年份
  movie_id: string | null    // 关联电影 ID
  status: SearchStatus  // 搜索状态
  keywords_json: string | null  // 关键词列表（JSON 字符串）
  error_message: string | null  // 失败原因
  created_at: string    // 创建时间
  completed_at: string | null   // 完成时间
}

type SearchStatus = 'identifying' | 'searching' | 'completed' | 'failed'
```

### resources

```typescript
interface Resource {
  id: string            // 资源 ID（UUID）
  session_id: string    // 搜索会话 ID
  provider: string      // 来源（固定为 'btdigg'）
  title: string         // 资源标题
  magnet_uri: string    // 完整 magnet 链接
  info_hash: string     // info hash（用于去重）
  size_bytes: number | null     // 文件大小
  seeders: number | null        // 做种数
  files_json: string | null     // 文件列表（JSON 字符串）
  tags_json: string | null      // 解析标签（JSON 字符串）
  match_group: MatchGroup       // 匹配分组
  score_total: number | null    // 综合分
  score_breakdown_json: string | null  // 分数明细（JSON 字符串）
  score_reasons_json: string | null    // 评分理由（JSON 字符串）
  detail_url: string | null     // 来源详情页
  raw_json: string | null       // 原始响应
  created_at: string            // 创建时间
}

type MatchGroup = 'primary' | 'possible' | 'rejected'
```

### download_tasks

```typescript
interface DownloadTask {
  id: string            // 本地任务 ID（UUID）
  resource_id: string   // 关联资源 ID
  movie_id: string | null     // 关联电影 ID
  provider: string      // 固定为 '115'
  provider_task_id: string | null  // 115 返回的任务 ID
  save_dir: string | null     // 保存目录
  status: DownloadStatus      // 任务状态
  progress: number      // 进度（0-100）
  file_name: string | null    // 文件名
  size_bytes: number | null   // 文件大小
  error_message: string | null  // 失败原因
  last_raw_json: string | null  // 最后一次响应（过滤敏感字段）
  created_at: string    // 创建时间
  updated_at: string    // 更新时间
  completed_at: string | null  // 完成时间
}

type DownloadStatus = 'submitted' | 'downloading' | 'completed' | 'failed' | 'unknown'
```

---

## 3. 评分模型

### 评分维度

```typescript
interface ScoreBreakdown {
  match: number         // 匹配度（0-100）
  quality: number       // 画质（0-100）
  subtitle_audio: number  // 字幕/音轨（0-100）
  health: number        // 健康度（0-100）
  provider: number      // 来源可信度（0-100）
}

interface ScoreReasons {
  match: string[]       // 匹配度理由
  quality: string[]     // 画质理由
  subtitle_audio: string[]  // 字幕/音轨理由
  health: string[]      // 健康度理由
  provider: string[]    // 来源可信度理由
}
```

### 权重

```typescript
const SCORE_WEIGHTS = {
  match: 0.30,
  quality: 0.30,
  subtitle_audio: 0.20,
  health: 0.10,
  provider: 0.10,
}
```

### 分组规则

```typescript
// 主列表：match_score >= 70
// 可能相关：40 <= match_score < 70
// 不展示：match_score < 40
function getMatchGroup(matchScore: number): MatchGroup {
  if (matchScore >= 70) return 'primary'
  if (matchScore >= 40) return 'possible'
  return 'rejected'
}
```

---

## 4. 标签解析

### 资源标签

```typescript
interface ResourceTags {
  quality: QualityTag | null
  source: SourceTag | null
  codec: CodecTag | null
  hdr: HdrTag | null
  subtitle: SubtitleTag | null
  audio: AudioTag | null
}

type QualityTag = '4k' | '1080p' | '720p' | '480p' | 'unknown'
type SourceTag = 'BluRay' | 'WEB-DL' | 'WEBRip' | 'BDRip' | 'Remux' | 'CAM' | 'unknown'
type CodecTag = 'H.264' | 'H.265' | 'HEVC' | 'AV1' | 'unknown'
type HdrTag = 'HDR10' | 'Dolby Vision' | 'HDR' | null
type SubtitleTag = 'chinese_simplified' | 'chinese_traditional' | 'chinese_dual' | 'none' | 'unknown'
type AudioTag = 'mandarin' | 'cantonese' | 'dual_audio' | 'unknown'
```

---

## 5. 接口契约

### ResourceProvider

```python
class ResourceProvider:
    name: str

    async def search(self, query: str) -> list[RawResource]:
        ...
```

```typescript
interface RawResource {
  provider: string
  title: string
  magnet_uri: string
  info_hash: string
  size_bytes: number | null
  seeders: number | null
  files: string[] | null
  published_at: string | null
  detail_url: string | null
  raw: any
}
```

### OfflineDownloadClient

```python
class OfflineDownloadClient:
    async def add_magnet(self, magnet_uri: str, save_dir: str | None) -> AddTaskResult:
        ...

    async def get_task(self, provider_task_id: str) -> RemoteTaskStatus:
        ...

    async def list_tasks(self) -> list[RemoteTaskStatus]:
        ...
```

```typescript
interface AddTaskResult {
  provider_task_id: string
  status: string
}

interface RemoteTaskStatus {
  provider_task_id: string
  status: string
  progress: number | null
  file_name: string | null
  size_bytes: number | null
  error_message: string | null
}
```

---

## 6. 文件所有权

### 容易冲突的文件

| 文件 | Owner |
|------|-------|
| `backend/app/db/migrations.py` | 基础骨架 Agent |
| `backend/app/api/errors.py` | 基础骨架 Agent |
| `backend/app/models/*.py` | 基础骨架 Agent |
| `frontend/src/types/api.ts` | 前端 Agent |
| `docs/api.md` | 基础骨架 Agent |
| `docs/contracts.md` | 基础骨架 Agent |

### 规则

1. 后端业务 agent 不修改 `frontend/`
2. 前端 agent 不修改 `backend/app/services/`、`backend/app/providers/`、`backend/app/ranking/`
3. 数据库迁移由基础骨架 agent 统一维护
4. 共享类型文件只能由 owner 修改
