# MVDownload MVP 实现计划

> **执行说明：** 本计划基于 `MVP-方案设计.md`，用于指导后续实现。当前阶段只更新计划，不开始编码。真正执行时，每个阶段都应先写测试或探针，再写实现，并在阶段结束时完成自测和小粒度提交。

## 1. 实施原则

实施优先级：

1. 搜索质量优先：先保证影片识别、关键词、资源解析、排序和分组可靠。
2. BTDigg 是第一资源站目标：必须优先验证 BTDigg 当前可访问方式和解析稳定性。
3. 115 完整闭环属于 MVP：提交 magnet、查询任务状态、展示失败原因都在 MVP 范围内。
4. SQLite 是核心状态库：设置、搜索历史、资源快照、评分结果、用户选择和下载任务都必须落库。
5. 测试跟随功能前移：核心逻辑不等到最后补测，每个阶段都要包含对应测试。
6. 先本机开发环境完整跑通，再做 Docker Compose 交付化。

每个阶段都应能单独验收，避免把 TMDB、BTDigg、115、前端、数据库的问题混在一起排查。

## 2. 目标目录结构

后续实现建议采用以下结构。实际执行时可根据框架脚手架微调，但职责边界不应混淆。

```text
backend/
  app/
    main.py
    api/
      errors.py
      routes/
        health.py
        settings.py
        movies.py
        searches.py
        history.py
        downloads.py
    core/
      config.py
      logging.py
      security.py
      time.py
    db/
      connection.py
      migrations.py
      repositories/
        settings_repository.py
        movie_repository.py
        search_repository.py
        resource_repository.py
        download_task_repository.py
    models/
      settings.py
      movie.py
      search.py
      resource.py
      download.py
    services/
      tmdb_service.py
      movie_identity_service.py
      search_query_service.py
      resource_normalizer.py
      download_service.py
    providers/
      resource_provider.py
      btdigg_provider.py
      offline_download_client.py
      client_115.py
      mock_115_client.py
    ranking/
      ranking_engine.py
      match_score.py
      quality_score.py
      subtitle_audio_score.py
      health_score.py
    utils/
      magnet.py
      text.py
      masking.py
  scripts/
    probe_tmdb.py
    probe_btdigg.py
    probe_115.py
  tests/
    fixtures/
      tmdb/
      btdigg/
      115/
    unit/
    integration/

frontend/
  src/
    api/
      client.ts
      settings.ts
      movies.ts
      searches.ts
      history.ts
      downloads.ts
    components/
      AppShell.vue
      ScoreBreakdown.vue
      ResourceCard.vue
      MovieCandidateCard.vue
    views/
      SearchView.vue
      DownloadsView.vue
      HistoryView.vue
      SettingsView.vue
    stores/
      settingsStore.ts
      searchStore.ts
      downloadStore.ts
    types/
      api.ts

data/
  mvdownload.sqlite3

docs/
  api.md
  probes.md
  acceptance.md
```

## 3. 数据库约束和约定

SQLite 不只是缓存，必须在 M0 阶段确定基本约束，后续阶段只增量迁移。

通用约定：

- 本地主键使用 UUID 字符串。
- 时间字段统一使用 UTC ISO 字符串保存，前端展示时再转换为本地时间。
- JSON 字段统一保存为 UTF-8 JSON 字符串。
- 敏感字段只允许保存在 `settings` 表，不允许写入日志、错误详情或 `last_raw_json`。
- `magnet_uri` 在前端默认不完整展示，日志中最多保留 info hash 短码。

建议索引和约束：

- `settings.key` 为主键。
- `movies.tmdb_id` 建唯一索引，允许后续复用影片快照。
- `search_sessions.created_at` 建索引。
- `resources(session_id, info_hash)` 建唯一索引，保证同一搜索会话内按 info hash 去重。
- `resources.session_id`、`resources.match_group` 建索引。
- `download_tasks.resource_id`、`download_tasks.movie_id`、`download_tasks.updated_at` 建索引。
- `download_tasks.status` 限定为 `submitted`、`downloading`、`completed`、`failed`、`unknown`。

## 4. API 和错误模型基线

统一错误模型应在 M0 建立，不能等到最后补。

统一错误响应：

```json
{
  "error": {
    "code": "BTDIGG_UNAVAILABLE",
    "message": "BTDigg 暂时不可用，请稍后重试",
    "detail": "请求超时"
  }
}
```

错误处理要求：

- `detail` 不得包含 Token、Cookie、完整 magnet、115 原始账号信息。
- 外部服务错误必须转成稳定错误码。
- 单条资源解析失败不能导致整次搜索失败。
- 单个任务刷新失败不能抹掉最后一次成功状态。
- 后端日志必须复用脱敏工具。

基础错误码：

- `SETTINGS_MISSING_TMDB_TOKEN`
- `TMDB_UNAUTHORIZED`
- `TMDB_RATE_LIMITED`
- `TMDB_NO_MATCH`
- `BTDIGG_UNAVAILABLE`
- `BTDIGG_PARSE_FAILED`
- `RESOURCE_PARSE_FAILED`
- `115_COOKIE_MISSING`
- `115_COOKIE_INVALID`
- `115_ADD_TASK_FAILED`
- `115_REFRESH_FAILED`
- `DATABASE_ERROR`
- `UNKNOWN_ERROR`

## 5. M0：项目骨架、本机开发环境和设置闭环

目标：

- 创建后端 FastAPI 工程。
- 创建前端 Vue 3 控制台工程。
- 建立 SQLite 连接、迁移机制、基础表和仓储。
- 建立统一错误响应和敏感字段脱敏工具。
- 前端能访问后端健康检查。
- 设置页能保存和读取配置。

涉及文件：

- 创建 `backend/app/main.py`
- 创建 `backend/app/api/errors.py`
- 创建 `backend/app/api/routes/health.py`
- 创建 `backend/app/api/routes/settings.py`
- 创建 `backend/app/db/connection.py`
- 创建 `backend/app/db/migrations.py`
- 创建 `backend/app/db/repositories/settings_repository.py`
- 创建 `backend/app/utils/masking.py`
- 创建 `backend/tests/unit/test_masking.py`
- 创建 `backend/tests/integration/test_settings_repository.py`
- 创建 `frontend/src/components/AppShell.vue`
- 创建 `frontend/src/views/SettingsView.vue`
- 创建 `frontend/src/api/client.ts`
- 创建 `frontend/src/api/settings.ts`

主要任务：

- 初始化 `backend`、`frontend`、`data`、`docs`。
- 实现 `/api/health`。
- 实现统一错误响应中间件或异常处理器。
- 实现 SQLite 初始化和迁移机制。
- 建立 `settings` 表。
- 实现 `settings` 仓储。
- 实现 `mask_secret` 和 `mask_magnet`。
- 前端实现左侧导航和设置页基础表单。
- 设置页保存 TMDB Token、115 Cookie、默认保存目录、BTDigg 超时、缓存时间和任务刷新间隔。

测试要求：

- `test_masking.py` 覆盖 TMDB Token 只显示前 6 位和后 4 位。
- `test_masking.py` 覆盖 115 Cookie 默认完全隐藏。
- `test_settings_repository.py` 覆盖设置写入、读取、更新和敏感字段脱敏返回。

验收标准：

- 本机能启动前后端。
- 前端能显示后端连接正常。
- 设置页能保存 TMDB Token、115 Cookie、默认保存目录。
- 刷新页面后配置仍存在。
- 敏感字段不会明文返回。
- M0 相关单元测试和仓储测试通过。

## 6. M0.5：外部依赖探针和风险闸门

目标：

- 在正式投入复杂实现前验证 TMDB、BTDigg、115 的当前可用性。
- 形成 `docs/probes.md`，记录探针结果、失败现象和后续决策。

涉及文件：

- 创建 `backend/scripts/probe_tmdb.py`
- 创建 `backend/scripts/probe_btdigg.py`
- 创建 `backend/scripts/probe_115.py`
- 创建 `docs/probes.md`
- 创建或更新 `backend/tests/fixtures/tmdb/`
- 创建或更新 `backend/tests/fixtures/btdigg/`
- 创建或更新 `backend/tests/fixtures/115/`

主要任务：

- `probe_tmdb.py` 输入片名和年份，输出 TMDB 候选、详情、别名和推荐关键词。
- `probe_btdigg.py` 输入关键词，输出原始响应、标题、magnet、info hash、大小和健康度字段。
- `probe_115.py` 使用手动提供的 Cookie 和测试 magnet，验证 Cookie、添加任务、查询任务状态。
- 保存 BTDigg 原始响应样例作为 fixture。
- 保存 TMDB mock 响应作为 fixture。
- 在 `docs/probes.md` 记录探针日期、接口、输入、输出摘要和结论。

风险决策：

- 如果 TMDB 不可用：暂停影片识别实现，先解决 Token 或网络问题。
- 如果 BTDigg 不可访问或无法提取 magnet：记录为 MVP 阻塞风险，先完成核心算法和 mock provider，不急于做真实搜索 UI。
- 如果 115 无法稳定添加或查询任务：先用 `mock_115_client.py` 跑通下载闭环，再单独处理真实 client。

验收标准：

- 三个探针至少完成 TMDB 和 BTDigg 验证。
- BTDigg fixture 可用于后续 provider 测试。
- `docs/probes.md` 能说明外部依赖是否阻塞 MVP。

## 7. M1：TMDB 影片识别

目标：

- 实现 TMDB 客户端。
- 实现影片识别 API。
- 实现候选影片置信度。
- 前端展示候选影片和推荐结果。

涉及文件：

- 创建 `backend/app/services/tmdb_service.py`
- 创建 `backend/app/services/movie_identity_service.py`
- 创建 `backend/app/api/routes/movies.py`
- 创建 `backend/app/db/repositories/movie_repository.py`
- 创建 `backend/tests/unit/test_movie_identity_service.py`
- 创建 `backend/tests/integration/test_tmdb_service.py`
- 创建 `frontend/src/api/movies.ts`
- 创建 `frontend/src/components/MovieCandidateCard.vue`
- 修改 `frontend/src/views/SearchView.vue`

主要任务：

- 从 settings 仓储读取 TMDB Token。
- 调用 `search/movie`。
- 调用 `movie/{id}`。
- 调用 `movie/{id}/alternative_titles`。
- 实现标题相似度、年份匹配、别名匹配和热度加权。
- 实现 `POST /api/movies/identify`。
- 前端展示候选影片列表、推荐结果、置信度和推荐理由。
- 用户确认影片后在前端保留 `tmdb_id`，供搜索阶段使用。

测试要求：

- 使用 TMDB fixture 测试《盗梦空间》2010 能推荐 Inception。
- 测试 `Inception` 2010 与《盗梦空间》匹配到同一 TMDB ID。
- 测试同名或相近年份候选不会静默选择低置信结果。
- 测试 Token 缺失返回 `SETTINGS_MISSING_TMDB_TOKEN`。
- 测试 Token 无效返回 `TMDB_UNAUTHORIZED`。

验收标准：

- 输入《盗梦空间》2010 能匹配 Inception。
- 输入 `Inception` 2010 能匹配同一电影。
- 多个候选时必须由用户确认。
- Token 缺失或无效时显示明确错误。
- M1 测试通过。

## 8. M2：资源核心算法

目标：

- 先在离线 fixture 上实现资源搜索核心算法。
- 不依赖真实 BTDigg 或前端，即可验证搜索质量。

涉及文件：

- 创建 `backend/app/services/search_query_service.py`
- 创建 `backend/app/utils/magnet.py`
- 创建 `backend/app/services/resource_normalizer.py`
- 创建 `backend/app/ranking/match_score.py`
- 创建 `backend/app/ranking/quality_score.py`
- 创建 `backend/app/ranking/subtitle_audio_score.py`
- 创建 `backend/app/ranking/health_score.py`
- 创建 `backend/app/ranking/ranking_engine.py`
- 创建 `backend/tests/unit/test_search_query_service.py`
- 创建 `backend/tests/unit/test_magnet.py`
- 创建 `backend/tests/unit/test_resource_normalizer.py`
- 创建 `backend/tests/unit/test_ranking_engine.py`

主要任务：

- 实现关键词生成，单次最多 6 个关键词。
- 实现 magnet `btih` 解析和无效 magnet 过滤。
- 实现 info hash 去重规则。
- 实现画质、片源、编码、HDR、Remux 标签解析。
- 实现中文字幕、国粤音轨、多音轨和冲突信息解析。
- 实现匹配度评分。
- 实现画质评分。
- 实现字幕/音轨评分。
- 实现健康度标准化，缺失时给 50。
- 实现来源可信度，BTDigg 默认 60。
- 实现综合分公式和 1 位小数保留。
- 实现 `primary`、`possible`、`rejected` 分组。

测试要求：

- 关键词生成覆盖原名、中文名、年份、去标点标题和别名去重。
- magnet 测试覆盖标准 `btih`、大小写 hash、无效 magnet。
- 标签解析覆盖 2160p、1080p、720p、Remux、HDR、WEB-DL、BluRay、CAM。
- 字幕/音轨覆盖中字、CHS、CHT、Chinese、Mandarin、Cantonese、RAW、无中字。
- 匹配度覆盖完整命中、缺少年份、年份冲突、只命中部分标题、明显其他电影。
- 分组规则覆盖 `match_score >= 70` 进入主列表，`40 <= match_score < 70` 进入可能相关，`< 40` 进入 rejected。

验收标准：

- 核心算法不依赖真实外部网络即可测试。
- 每条有效资源都有 `score_total`、`score_breakdown` 和 `score_reasons`。
- 明显错误资源不进入前端默认展示列表。
- M2 测试通过。

## 9. M3：BTDigg Provider 和搜索缓存

目标：

- 实现 BTDigg Provider。
- 基于探针结果解析真实 BTDigg 响应。
- 支持请求超时、并发限制、缓存和 fixture 回归测试。

涉及文件：

- 创建 `backend/app/providers/resource_provider.py`
- 创建 `backend/app/providers/btdigg_provider.py`
- 创建 `backend/app/db/repositories/search_cache_repository.py`
- 创建 `backend/tests/integration/test_btdigg_provider.py`
- 创建 `backend/tests/integration/test_search_cache_repository.py`
- 更新 `backend/tests/fixtures/btdigg/`

主要任务：

- 定义 `ResourceProvider.search(query)` 接口。
- 实现 `BTDiggProvider.search(query)`。
- 按探针确认的 URL、参数、分页和页面结构解析结果。
- 提取标题、magnet、info hash、大小、seeders 或热度、详情页和原始响应。
- 使用 settings 中的 `btdigg_timeout_seconds`。
- 实现 BTDigg 并发数默认 2。
- 实现关键词缓存，缓存时间由 `search_cache_ttl_seconds` 控制。
- BTDigg 失败时返回稳定错误，不影响 TMDB 和设置模块。

测试要求：

- 使用保存的 BTDigg HTML 或 JSON fixture 测试解析。
- 测试没有 seeders 时健康度字段为空，后续评分给中性分。
- 测试无效 magnet 不进入 provider 输出。
- 测试缓存命中时不重复调用 provider。
- 测试超时返回 `BTDIGG_UNAVAILABLE`。
- 测试结构变化返回 `BTDIGG_PARSE_FAILED`。

验收标准：

- 使用关键词能获取 BTDigg 搜索结果。
- 能解析出有效 magnet 和 info hash。
- BTDigg fixture 测试稳定通过。
- Provider 模块不影响 TMDB 和设置模块。

## 10. M4：搜索编排、落库和搜索 API

目标：

- 打通 TMDB 确认影片后的搜索流程。
- 保存搜索会话、影片快照、关键词、候选资源、评分结果和原始数据。
- 提供搜索结果查询 API。

涉及文件：

- 创建 `backend/app/api/routes/searches.py`
- 创建 `backend/app/db/repositories/search_repository.py`
- 创建 `backend/app/db/repositories/resource_repository.py`
- 更新 `backend/app/db/repositories/movie_repository.py`
- 创建 `backend/tests/integration/test_search_flow.py`
- 创建 `backend/tests/integration/test_resource_repository.py`

主要任务：

- 建立 `movies` 表写入和复用逻辑。
- 建立 `search_sessions` 表写入。
- 建立 `resources` 表写入。
- 实现 `POST /api/searches`。
- 实现 `GET /api/searches/{session_id}`。
- 创建搜索会话时保存用户输入、TMDB ID 和影片快照。
- 按关键词优先级调用 BTDigg Provider。
- P0 关键词已获得不少于 10 条主列表资源时停止低优先级搜索。
- 调用资源归一化、评分和分组。
- 保存所有候选资源，包括 rejected 的数量和调试数据。
- 单条资源解析失败时记录原因，但不中断整次搜索。

测试要求：

- 用 TMDB fixture 和 BTDigg fixture 跑通完整搜索编排。
- 测试重复 info hash 在同一 session 内去重。
- 测试重新搜索同一影片创建新 session，不覆盖旧 session。
- 测试单条资源解析失败不会导致搜索失败。
- 测试资源快照、分数明细和评分理由能落库并读回。

验收标准：

- `POST /api/searches` 返回 `session_id`、影片快照、关键词、主列表和可能相关列表。
- `GET /api/searches/{session_id}` 能回看完整快照。
- 搜索失败时会话保存失败状态和错误原因。
- M4 测试通过。

## 11. M5：前端搜索体验和资源结果展示

目标：

- 实现桌面控制台搜索页。
- 展示影片候选、搜索阶段、主列表、可能相关列表和分数明细。
- 用户能从资源条目发起下载提交。

涉及文件：

- 创建或更新 `frontend/src/views/SearchView.vue`
- 创建 `frontend/src/components/ScoreBreakdown.vue`
- 创建 `frontend/src/components/ResourceCard.vue`
- 创建 `frontend/src/api/searches.ts`
- 创建 `frontend/src/stores/searchStore.ts`
- 更新 `frontend/src/types/api.ts`

主要任务：

- 搜索页顶部输入电影名和年份。
- 展示识别影片、生成关键词、搜索 BTDigg、解析资源、评分排序等阶段状态。
- 如果 TMDB 返回多个候选，要求用户确认其中一个。
- 展示影片卡片和本次关键词。
- 主列表和可能相关列表都完整显示，不折叠隐藏。
- 每条资源展示标题、来源、大小、画质、字幕/音轨、健康度、综合分、五维分数、info hash 短码和可能相关原因。
- 提供“提交到 115”按钮。
- 错误提示使用后端统一错误 `message`。

测试要求：

- 前端至少覆盖 API 类型和 store 的基础单元测试。
- 手动验收桌面布局，确保搜索页、资源卡片、分数明细不挤压错位。
- 确认敏感字段和完整 magnet 不在 UI 默认明文展示。

验收标准：

- 输入片名和年份后能看到 TMDB 候选。
- 确认影片后能看到主列表和可能相关列表。
- 每条资源能看到综合分和五维分数明细。
- 明显错误资源不展示在默认列表。
- UI 不影响设置页已有功能。

## 12. M6：搜索历史和历史回看

目标：

- 实现搜索历史和下载历史入口中的搜索部分。
- 支持从历史查看当时的影片快照、关键词、候选资源、分组和评分结果。
- 支持重新搜索同一影片。

涉及文件：

- 创建 `backend/app/api/routes/history.py`
- 更新 `backend/app/db/repositories/search_repository.py`
- 创建 `backend/tests/integration/test_history_api.py`
- 创建 `frontend/src/views/HistoryView.vue`
- 创建 `frontend/src/api/history.ts`

主要任务：

- 实现 `GET /api/history/searches`。
- 实现 `GET /api/history/searches/{session_id}`。
- 历史摘要展示用户输入片名、年份、TMDB 匹配电影、资源数量、高置信数量、可能相关数量、是否提交下载和创建时间。
- 历史详情展示当时保存的影片快照、关键词、主列表、可能相关列表和评分明细。
- 重新搜索同一影片时创建新搜索会话，不覆盖旧记录。

测试要求：

- 测试历史列表按创建时间倒序。
- 测试历史详情返回完整快照。
- 测试重新搜索创建新 session。
- 测试搜索失败的历史也能展示失败原因。

验收标准：

- 搜索完成后刷新页面，历史仍可查看。
- 历史详情能完整回看当时结果。
- 重新搜索不会覆盖旧记录。
- M6 测试通过。

## 13. M7：115 下载闭环

目标：

- 先用 mock client 跑通下载 API、数据库和前端任务页。
- 再接入真实 115 Cookie 验证、添加 magnet 和任务状态查询。
- 保存文件名、大小、进度、状态和失败原因。

涉及文件：

- 创建 `backend/app/providers/offline_download_client.py`
- 创建 `backend/app/providers/mock_115_client.py`
- 创建 `backend/app/providers/client_115.py`
- 创建 `backend/app/services/download_service.py`
- 创建 `backend/app/api/routes/downloads.py`
- 创建 `backend/app/db/repositories/download_task_repository.py`
- 创建 `backend/tests/unit/test_download_service.py`
- 创建 `backend/tests/integration/test_download_api.py`
- 创建 `frontend/src/views/DownloadsView.vue`
- 创建 `frontend/src/api/downloads.ts`
- 创建 `frontend/src/stores/downloadStore.ts`

主要任务：

- 定义 `OfflineDownloadClient.add_magnet`、`get_task`、`list_tasks`。
- 使用 `mock_115_client.py` 先跑通提交、刷新、失败和重新提交。
- 实现 `POST /api/settings/115-cookie/verify`。
- 实现 `POST /api/downloads`。
- 实现 `GET /api/downloads`。
- 实现 `GET /api/downloads/{task_id}`。
- 实现 `POST /api/downloads/{task_id}/refresh`。
- 添加 magnet 成功后创建 `download_task`。
- 添加 magnet 失败时创建 `failed` 任务并保存错误原因。
- 刷新任务时更新状态、进度、文件名、大小、失败原因和过滤后的 `last_raw_json`。
- 连续刷新失败 3 次后标记为 `unknown`，保留最后一次成功状态。
- 只有 `failed` 或 `unknown` 任务允许重新提交，重新提交创建新任务。

测试要求：

- mock client 测试提交成功、提交失败、刷新成功、刷新失败。
- 测试 Cookie 缺失返回 `115_COOKIE_MISSING`。
- 测试 Cookie 无效返回 `115_COOKIE_INVALID`。
- 测试重新提交不会覆盖旧任务。
- 测试 `last_raw_json` 不包含 Cookie、Token、完整 magnet。
- 真实 115 client 用手动探针验收，不作为自动测试依赖。

验收标准：

- 设置页能验证 Cookie。
- 资源能提交到 115 或 mock 115。
- 任务页能展示进度、状态、文件名和大小。
- Cookie 失效时有明确提示。
- 任务失败时能保存失败原因，并允许重新提交。
- M7 自动测试通过。

## 14. M8：全链路验收、文档和质量收口

目标：

- 整理完整本机启动说明。
- 用代表性电影样例做人工验收。
- 补齐遗漏测试、错误兜底和日志脱敏检查。

涉及文件：

- 创建或更新 `README.md`
- 创建或更新 `docs/api.md`
- 创建或更新 `docs/acceptance.md`
- 更新相关测试文件

主要任务：

- README 写明后端启动、前端启动、SQLite 数据目录、设置页配置方式。
- `docs/api.md` 记录核心 API 请求和响应。
- `docs/acceptance.md` 记录人工验收样例和结果。
- 整理 10 到 20 个电影样例。
- 至少选择 5 个代表性电影做完整搜索验收。
- 检查所有错误码是否都有用户可理解提示。
- 检查日志、错误响应、历史快照、115 原始响应都没有敏感信息。
- 检查 UI 页面之间不会互相破坏布局和交互。

代表性样例：

- 《盗梦空间》2010：中英文片名、资源多。
- `Inception` 2010：英文输入同一电影。
- 《英雄》2002：中文短标题，容易混淆。
- `Dune` 2021：同名和系列资源多。
- 《千与千寻》2001：日文动画、多语言标题。
- 一部冷门老片：验证资源少时的可能相关列表。

验收标准：

- 本机从设置到搜索、排序、提交、任务进度、历史回看完整跑通。
- 核心单元测试和集成测试通过。
- 至少 5 个代表性电影样例搜索结果合理。
- README 足以让新开发者在本机启动项目。
- 敏感信息脱敏检查通过。

## 15. M9：Docker Compose 交付化

目标：

- 在本机闭环稳定后补齐 Docker Compose。
- 配置 SQLite 持久化目录。
- 配置前后端服务连接。
- 验证 Windows + WSL2 环境。

涉及文件：

- 创建 `backend/Dockerfile`
- 创建 `frontend/Dockerfile`
- 创建 `docker-compose.yml`
- 创建或更新 `.dockerignore`
- 更新 `README.md`

主要任务：

- 编写后端 Dockerfile。
- 编写前端 Dockerfile 或静态构建服务。
- 编写 `docker-compose.yml`。
- 挂载 SQLite 数据目录。
- 配置前端访问后端的服务地址。
- 配置默认数据目录。
- 验证服务启动顺序。
- 验证重启后数据保留。

验收标准：

- Docker Compose 能启动前后端。
- SQLite 数据重启后保留。
- 前端可访问后端。
- 核心功能与本机开发环境一致。

## 16. 多 Agent 并行开发策略

本项目后续计划使用多个 agent 并行开发。并行前必须先冻结共享契约，否则容易出现 API 类型、数据库迁移、错误码和前后端字段互相踩踏。

### 16.1 串行基础阶段

以下内容必须先由一个基础 agent 完成，不建议并行：

- M0 项目骨架、本机开发环境和设置闭环。
- 统一错误模型和错误码枚举。
- SQLite 迁移机制和初始 schema。
- 后端基础目录结构。
- 前端基础目录结构。
- `docs/api.md` 的 API 契约草案。
- `docs/contracts.md` 的共享类型和字段命名约定。
- `frontend/src/types/api.ts` 的初始类型。

基础阶段完成后，才能开始业务模块并行。

### 16.2 契约冻结要求

并行 agent 开始前，需要冻结以下契约。冻结不是永久不变，而是任何变更都必须先同步到对应文档和类型文件，再通知相关 agent。

- API 路径、请求体、响应体和错误响应格式。
- Pydantic schema 与 TypeScript API types 的字段名。
- SQLite 表名、字段名、索引和迁移编号规则。
- `ResourceProvider` 输入输出类型。
- `OfflineDownloadClient` 输入输出类型。
- `Ranking Engine` 输入输出类型。
- 错误码枚举。
- ID、时间、JSON 字段和敏感字段脱敏约定。

建议新增文档：

- `docs/contracts.md`：记录共享领域类型、字段命名、状态枚举和跨模块接口。
- `docs/agent-work-packages.md`：记录每个 agent 的文件所有权、任务边界、验收命令和交付摘要。

### 16.3 文件所有权规则

每个 agent 必须拥有清晰文件范围，默认不能跨范围修改。

- 后端业务 agent 不修改 `frontend/`。
- 前端 agent 不修改 `backend/app/services/`、`backend/app/providers/`、`backend/app/ranking/`。
- 数据库迁移由基础/数据层 agent 统一维护，其他 agent 只提交 schema 需求说明。
- 共享类型文件只能由契约 owner 修改，或在协调者确认后修改。
- 集成 agent 可以连接各模块，但不应重写模块内部实现。
- 文档 agent 可以更新 README、验收文档和 API 文档，但字段变更必须来自契约 owner。

容易冲突的文件：

- `backend/app/db/migrations.py`
- `backend/app/api/errors.py`
- `backend/app/models/*.py`
- `frontend/src/types/api.ts`
- `docs/api.md`
- `docs/contracts.md`

这些文件需要指定 owner，避免多个 agent 同时编辑。

### 16.4 Mock 和 Fixture 规则

前后端并行时，不能让前端 agent 阻塞等待后端真实 API。

- 前端搜索页基于 `docs/api.md` 和 mock response 开发。
- BTDigg Provider 基于 `backend/tests/fixtures/btdigg/` 开发。
- TMDB 识别基于 `backend/tests/fixtures/tmdb/` 做自动测试。
- 115 下载闭环先基于 `mock_115_client.py` 跑通 API、数据库和 UI。
- 真实外部服务探针结果写入 `docs/probes.md`，不作为普通单元测试依赖。

### 16.5 集成规则

并行开发结束后，必须由集成 agent 做收口：

- 对照 `docs/contracts.md` 检查字段和状态枚举一致。
- 运行后端核心测试。
- 运行前端类型检查和构建。
- 跑通至少一个 fixture 搜索流程。
- 检查日志、错误响应和历史快照不泄露敏感信息。
- 更新 `docs/agent-work-packages.md` 中的完成状态和集成风险。

## 17. 并行工作包

### 工作包 A：基础骨架与共享契约

依赖：无。

范围：

- M0 项目骨架。
- 统一错误模型。
- SQLite 迁移机制。
- settings 仓储。
- `docs/api.md` 初稿。
- `docs/contracts.md` 初稿。
- `frontend/src/types/api.ts` 初稿。

文件所有权：

- `backend/app/main.py`
- `backend/app/api/errors.py`
- `backend/app/db/`
- `backend/app/models/`
- `backend/app/utils/masking.py`
- `frontend/src/types/api.ts`
- `docs/api.md`
- `docs/contracts.md`

交付要求：

- 设置页闭环可用。
- 敏感字段脱敏测试通过。
- 其他 agent 可以基于契约文档开工。

### 工作包 B：TMDB 影片识别

依赖：工作包 A。

范围：

- M1 TMDB 客户端。
- 影片识别服务。
- 置信度计算。
- TMDB fixture 测试。

文件所有权：

- `backend/app/services/tmdb_service.py`
- `backend/app/services/movie_identity_service.py`
- `backend/app/api/routes/movies.py`
- `backend/tests/fixtures/tmdb/`
- `backend/tests/unit/test_movie_identity_service.py`
- `backend/tests/integration/test_tmdb_service.py`

交付要求：

- 不修改搜索编排和前端页面。
- 输出 `POST /api/movies/identify` 的实际 schema 差异，如有变更先更新契约。

### 工作包 C：资源解析与评分核心

依赖：工作包 A。

范围：

- M2 关键词生成。
- magnet 解析。
- 标签解析。
- 五维评分。
- 主列表、可能相关列表、rejected 分组。

文件所有权：

- `backend/app/services/search_query_service.py`
- `backend/app/utils/magnet.py`
- `backend/app/services/resource_normalizer.py`
- `backend/app/ranking/`
- `backend/tests/unit/test_search_query_service.py`
- `backend/tests/unit/test_magnet.py`
- `backend/tests/unit/test_resource_normalizer.py`
- `backend/tests/unit/test_ranking_engine.py`

交付要求：

- 完全基于离线样例测试。
- 不调用真实 BTDigg。
- 不修改数据库迁移。

### 工作包 D：BTDigg Provider

依赖：工作包 A、M0.5 BTDigg 探针结果。

范围：

- M3 BTDigg Provider。
- BTDigg fixture。
- 搜索缓存仓储需求。
- 超时、解析失败和结构变化处理。

文件所有权：

- `backend/app/providers/resource_provider.py`
- `backend/app/providers/btdigg_provider.py`
- `backend/tests/fixtures/btdigg/`
- `backend/tests/integration/test_btdigg_provider.py`

交付要求：

- Provider 输出必须符合 `ResourceProvider` 契约。
- 如需新增缓存表，先向工作包 A 或集成 owner 提交 schema 需求。

### 工作包 E：115 下载服务

依赖：工作包 A。

范围：

- M7 `OfflineDownloadClient` 接口。
- mock 115 client。
- 下载服务。
- 下载 API。
- 下载任务仓储需求。

文件所有权：

- `backend/app/providers/offline_download_client.py`
- `backend/app/providers/mock_115_client.py`
- `backend/app/providers/client_115.py`
- `backend/app/services/download_service.py`
- `backend/app/api/routes/downloads.py`
- `backend/tests/unit/test_download_service.py`
- `backend/tests/integration/test_download_api.py`

交付要求：

- 先 mock 跑通，再接真实 115。
- 如需修改 `download_tasks` schema，先向数据层 owner 提交需求。
- 不修改资源搜索模块。

### 工作包 F：搜索编排集成

依赖：工作包 B、C、D 的接口稳定版本。

范围：

- M4 搜索会话。
- 影片快照落库。
- 资源落库。
- 调用关键词、Provider、归一化、评分和分组。
- 搜索 API。

文件所有权：

- `backend/app/api/routes/searches.py`
- `backend/app/db/repositories/search_repository.py`
- `backend/app/db/repositories/resource_repository.py`
- `backend/tests/integration/test_search_flow.py`
- `backend/tests/integration/test_resource_repository.py`

交付要求：

- 只做编排和集成，不重写 B/C/D 的内部实现。
- 对字段不一致问题提交契约变更，而不是局部兼容多个版本。

### 工作包 G：前端搜索体验

依赖：工作包 A 的 API 契约；可与 B、C、D、F 并行。

范围：

- M5 搜索页。
- 影片候选展示。
- 阶段状态展示。
- 资源卡片和分数明细。

文件所有权：

- `frontend/src/views/SearchView.vue`
- `frontend/src/components/ScoreBreakdown.vue`
- `frontend/src/components/ResourceCard.vue`
- `frontend/src/components/MovieCandidateCard.vue`
- `frontend/src/api/movies.ts`
- `frontend/src/api/searches.ts`
- `frontend/src/stores/searchStore.ts`

交付要求：

- 基于 mock response 开发。
- 不修改后端。
- 不展示完整 magnet、Cookie、Token。

### 工作包 H：历史和任务前端

依赖：工作包 A 的 API 契约；任务页依赖工作包 E 的 mock API。

范围：

- M6 历史页前端。
- M7 下载任务页前端。
- 历史详情。
- 手动刷新和重新提交 UI。

文件所有权：

- `frontend/src/views/HistoryView.vue`
- `frontend/src/views/DownloadsView.vue`
- `frontend/src/api/history.ts`
- `frontend/src/api/downloads.ts`
- `frontend/src/stores/downloadStore.ts`

交付要求：

- 基于 mock response 开发。
- 不修改后端服务实现。
- 保持桌面控制台布局一致。

### 工作包 I：探针、验收文档和 Docker

依赖：M0 基础目录；Docker 依赖 M8 功能闭环。

范围：

- M0.5 探针。
- M8 README、API 文档、验收样例。
- M9 Docker Compose。

文件所有权：

- `backend/scripts/probe_tmdb.py`
- `backend/scripts/probe_btdigg.py`
- `backend/scripts/probe_115.py`
- `docs/probes.md`
- `docs/acceptance.md`
- `README.md`
- `backend/Dockerfile`
- `frontend/Dockerfile`
- `docker-compose.yml`

交付要求：

- 探针结果必须说明日期、输入、输出摘要和结论。
- Docker 只在本机闭环稳定后开始。

## 18. 推荐开发顺序

### 18.1 第 0 波：串行基础

1. 工作包 A：基础骨架与共享契约。
2. M0.5 中至少完成 TMDB 和 BTDigg 探针。

第 0 波完成标准：

- 设置闭环可用。
- 统一错误模型可用。
- 数据库迁移机制可用。
- `docs/api.md` 和 `docs/contracts.md` 足够支撑并行开发。
- BTDigg 是否阻塞已有初步结论。

### 18.2 第 1 波：后端核心能力并行

可并行：

1. 工作包 B：TMDB 影片识别。
2. 工作包 C：资源解析与评分核心。
3. 工作包 D：BTDigg Provider。
4. 工作包 E：115 下载服务 mock-first。

第 1 波完成标准：

- 各模块测试独立通过。
- 各模块输出符合共享契约。
- 外部服务不稳定时有 fixture 或 mock 兜底。

### 18.3 第 2 波：集成和前端并行

可并行：

1. 工作包 F：搜索编排集成。
2. 工作包 G：前端搜索体验。
3. 工作包 H：历史和任务前端。
4. 工作包 I：验收文档中不依赖 Docker 的部分。

第 2 波完成标准：

- fixture 搜索流程跑通。
- 前端可基于 mock 或真实 API 展示完整搜索结果。
- 历史和任务页面不会破坏控制台布局。

### 18.4 第 3 波：收口和交付

1. M8 全链路验收、文档和质量收口。
2. M9 Docker Compose 交付化。

第 3 波完成标准：

- 本机功能闭环完成。
- 核心测试通过。
- 至少 5 个代表性电影样例验收完成。
- Docker Compose 可启动并持久化 SQLite。

## 19. 阶段提交建议

每个阶段建议至少一个提交；如果阶段较大，应拆成多个小提交。commit message 使用中文。

建议提交粒度：

- `初始化项目骨架和设置存储`
- `添加外部依赖探针`
- `实现 TMDB 影片识别`
- `实现资源解析与评分规则`
- `接入 BTDigg 搜索解析`
- `实现搜索会话落库`
- `完善搜索页结果展示`
- `实现搜索历史回看`
- `实现 115 下载任务闭环`
- `补齐本机验收文档`
- `添加 Docker Compose 交付配置`

## 20. MVP 完成定义

MVP 功能完成必须满足：

- 本机前后端可启动。
- 设置可保存和脱敏读取。
- TMDB 影片识别可用。
- BTDigg 搜索可用，或已明确记录阻塞并以 fixture/mock 跑通搜索链路。
- 资源解析、评分、分组可用。
- 搜索历史可回看。
- 115 添加任务和进度查询可用，或真实接口风险已记录且 mock 闭环可用。
- 下载历史可回看。
- 常见错误有明确提示。
- 核心测试通过。
- 至少 5 个代表性电影完成手动验收。

MVP 交付完成额外满足：

- Docker Compose 有可用交付方案。
- SQLite 数据可持久化。
- README 覆盖本机启动和 Docker 启动。

## 21. 当前计划自我审查

覆盖性检查：

- 方案中的设置、TMDB、BTDigg、资源解析、评分分组、搜索历史、115 下载、错误处理、SQLite、测试和 Docker 均已有对应阶段。
- BTDigg 和 115 的外部不确定性已前置到 M0.5 和 M7 的 mock-first 策略中。
- 核心逻辑测试已分散到 M1、M2、M3、M4、M7，而不是集中到最后。

技术问题和方案选择：

- 问题 1：BTDigg 页面结构可能变化，导致 Provider 脆弱。
  - 方案 A：先用探针和 fixture 固定当前结构，失败时明确记录阻塞。
  - 方案 B：抽象 `ResourceProvider`，后续可替换或增加资源站，但 MVP 不提前做插件市场。
- 问题 2：115 接口稳定性不可控。
  - 方案 A：mock client 先跑通产品闭环，真实 client 单独接入。
  - 方案 B：如果接口不可用，再评估 Playwright 兜底，但不作为默认路径。
- 问题 3：Docker 与本机开发环境可能引入差异。
  - 方案 A：先完成功能闭环，再做 Docker 化。
  - 方案 B：若后续需要交付给非开发用户，再把 Docker Compose 作为交付完成门槛。

改动影响检查：

- 本次只修改计划文档，不修改代码、配置或运行环境。
- 文档使用中文，技术术语保留英文。
- 后续实现时需要继续遵守 UTF-8 编码和中文 commit message 约定。
