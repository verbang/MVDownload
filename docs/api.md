# MVDownload API 文档

> 本文档记录 MVP 阶段的所有 API 接口。

## 基础信息

- 基础路径：`/api`
- 响应格式：JSON
- 字符编码：UTF-8

## 统一错误响应

所有错误接口返回统一格式：

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "用户可理解的错误描述",
    "detail": "可选的详细信息（不含敏感信息）"
  }
}
```

### 错误码列表

| 错误码 | 说明 |
|--------|------|
| `SETTINGS_MISSING_TMDB_TOKEN` | 缺少 TMDB Token |
| `SETTINGS_MISSING_115_COOKIE` | 缺少 115 Cookie |
| `TMDB_UNAUTHORIZED` | TMDB Token 无效 |
| `TMDB_RATE_LIMITED` | TMDB 请求限流 |
| `TMDB_NO_MATCH` | 没有找到可信影片 |
| `TMDB_REQUEST_FAILED` | TMDB 请求失败 |
| `BTDIGG_UNAVAILABLE` | BTDigg 不可访问 |
| `BTDIGG_PARSE_FAILED` | BTDigg 页面解析失败 |
| `RESOURCE_PARSE_FAILED` | 资源解析失败 |
| `RESOURCE_INVALID_MAGNET` | 无效的 magnet 链接 |
| `115_COOKIE_MISSING` | 缺少 115 Cookie |
| `115_COOKIE_INVALID` | 115 Cookie 无效或过期 |
| `115_ADD_TASK_FAILED` | 添加离线任务失败 |
| `115_REFRESH_FAILED` | 刷新任务状态失败 |
| `DATABASE_ERROR` | 数据库错误 |
| `UNKNOWN_ERROR` | 未知错误 |

---

## 设置 API

### GET /api/settings

获取所有设置（敏感字段脱敏返回）。

**响应：**

```json
[
  {
    "key": "tmdb_access_token",
    "value": null,
    "is_secret": true,
    "updated_at": "2024-01-01T00:00:00Z",
    "value_preview": "abc123****789"
  },
  {
    "key": "default_save_dir",
    "value": "/Movies",
    "is_secret": false,
    "updated_at": "2024-01-01T00:00:00Z"
  }
]
```

### PUT /api/settings

批量更新设置。

**请求体：**

```json
{
  "tmdb_access_token": "new_token",
  "default_save_dir": "/Movies"
}
```

**响应：**

```json
[
  {
    "key": "tmdb_access_token",
    "value": null,
    "is_secret": true,
    "updated_at": "2024-01-01T00:00:00Z"
  }
]
```

---

## 影片识别 API

### POST /api/movies/identify

识别影片，返回候选列表。

**请求体：**

```json
{
  "title": "盗梦空间",
  "year": 2010
}
```

**响应：**

```json
{
  "candidates": [
    {
      "tmdb_id": 27205,
      "title": "Inception",
      "localized_title": "盗梦空间",
      "year": 2010,
      "poster_url": "https://image.tmdb.org/t/p/w500/...",
      "confidence": 96,
      "reason": "年份一致，中文名和原名匹配"
    }
  ],
  "recommended_tmdb_id": 27205
}
```

---

## 搜索 API

### POST /api/searches

创建搜索会话并执行搜索。

**请求体：**

```json
{
  "query_title": "盗梦空间",
  "query_year": 2010,
  "tmdb_id": 27205
}
```

**响应：**

```json
{
  "session_id": "search_123",
  "status": "completed",
  "movie": {
    "tmdb_id": 27205,
    "title": "Inception",
    "localized_title": "盗梦空间",
    "year": 2010
  },
  "keywords": ["Inception 2010", "盗梦空间 2010"],
  "resources": {
    "primary": [],
    "possible": []
  }
}
```

### GET /api/searches/{session_id}

获取搜索会话详情。

**响应：**

```json
{
  "session_id": "search_123",
  "query_title": "盗梦空间",
  "query_year": 2010,
  "movie": {},
  "keywords": [],
  "resources": {
    "primary": [],
    "possible": []
  },
  "created_at": "2024-01-01T00:00:00Z"
}
```

---

## 历史 API

### GET /api/history/searches

获取搜索历史列表。

**响应：**

```json
[
  {
    "session_id": "search_123",
    "query_title": "盗梦空间",
    "query_year": 2010,
    "movie_title": "Inception",
    "resource_count": 25,
    "primary_count": 18,
    "possible_count": 7,
    "has_download": true,
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

### GET /api/history/searches/{session_id}

获取搜索历史详情。

---

## 下载 API

### POST /api/downloads

提交资源到 115 下载。

**请求体：**

```json
{
  "resource_id": "res_123",
  "save_dir": "/Movies"
}
```

**响应：**

```json
{
  "task_id": "task_123",
  "status": "submitted",
  "provider_task_id": "115_task_id"
}
```

### GET /api/downloads

获取下载任务列表。

**响应：**

```json
[
  {
    "task_id": "task_123",
    "movie_title": "盗梦空间",
    "resource_title": "Inception.2010.1080p.BluRay",
    "file_name": "Inception.2010.1080p.BluRay.x264.mkv",
    "size_bytes": 2147483648,
    "progress": 85.5,
    "status": "downloading",
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T01:00:00Z"
  }
]
```

### GET /api/downloads/{task_id}

获取单个任务详情。

### POST /api/downloads/{task_id}/refresh

刷新任务状态。

---

## 健康检查 API

### GET /api/health

**响应：**

```json
{
  "status": "ok",
  "service": "mvdownload"
}
```
