# MVDownload MVP 实现计划

## 1. 实施原则

本计划基于 `MVP-方案设计.md`。

实施优先级：

1. 搜索质量优先。
2. BTDigg 是第一资源站目标。
3. 115 完整闭环属于 MVP。
4. 设置、搜索历史、资源快照和下载任务都保存到 SQLite。
5. 先本机开发环境跑通，再 Docker 化。

每个阶段都应能单独验收，避免把 TMDB、BTDigg、115、前端、数据库的问题混在一起排查。

## 2. M0：项目骨架和本机开发环境

目标：

- 创建后端 FastAPI 工程。
- 创建前端 Vue 3 控制台工程。
- 创建 SQLite 初始化和配置读写。
- 前端能访问后端健康检查。
- 设置页能保存和读取配置。

主要任务：

- 初始化目录结构：`backend`、`frontend`、`data`、`docs`。
- 后端实现 `/api/health`。
- 后端实现 SQLite 连接和迁移机制。
- 后端实现 settings 仓储。
- 前端实现控制台基础布局。
- 前端实现设置页基础表单。
- 实现敏感字段脱敏返回。

验收标准：

- 本机能启动前后端。
- 前端能显示后端连接正常。
- 设置页能保存 TMDB Token、115 Cookie、默认保存目录。
- 再次刷新页面后配置仍存在。
- 敏感字段不会明文返回。

## 3. M1：TMDB 影片识别

目标：

- 实现 TMDB 客户端。
- 实现影片识别 API。
- 实现候选影片置信度。
- 前端展示候选影片和推荐结果。

主要任务：

- 实现 TMDB 鉴权读取。
- 调用 `search/movie`。
- 调用 `movie/{id}`。
- 调用 `movie/{id}/alternative_titles`。
- 实现标题相似度和年份匹配。
- 实现 `POST /api/movies/identify`。
- 前端展示候选影片列表。
- 用户确认影片后保留 TMDB ID。

验收标准：

- 输入《盗梦空间》2010 能匹配 Inception。
- 输入 `Inception` 2010 能匹配同一电影。
- 多个候选时必须由用户确认。
- Token 缺失或无效时显示明确错误。

## 4. M2：BTDigg 探针和 Provider

目标：

- 验证 BTDigg 当前可访问方式。
- 实现 BTDigg Provider。
- 提取标题、magnet、大小、seeders 或热度字段。
- 保存原始结果。

主要任务：

- 编写 `probe_btdigg` 探针。
- 验证 BTDigg 搜索 URL、参数、分页和结果结构。
- 实现 `ResourceProvider` 接口。
- 实现 `BTDiggProvider.search(query)`。
- 解析 magnet。
- 解析 info hash。
- 保存 provider 原始响应样例作为 fixture。

验收标准：

- 使用关键词能获取 BTDigg 搜索结果。
- 能解析出有效 magnet 和 info hash。
- BTDigg 失败时搜索会话记录失败原因。
- Provider 模块不影响 TMDB 和设置模块。

## 5. M3：资源解析、排序和分组

目标：

- 实现关键词生成。
- 实现资源归一化和去重。
- 实现标签解析。
- 实现五维评分。
- 实现主列表和可能相关列表。
- 前端展示综合分和各维度分数。

主要任务：

- 实现 Search Query Service。
- 实现 magnet 解析工具。
- 实现资源去重。
- 实现画质解析。
- 实现字幕/音轨解析。
- 实现健康度标准化。
- 实现匹配度计算。
- 实现 Ranking Engine。
- 实现 `POST /api/searches`。
- 实现 `GET /api/searches/{session_id}`。
- 前端展示主列表和可能相关列表。
- 前端展示五维分数明细。

验收标准：

- 每条资源都有 `score_total` 和 `score_breakdown`。
- 高置信资源进入主列表。
- 不确定资源进入可能相关列表。
- 明显错误资源不展示。
- 历史数据能保留资源快照。

## 6. M4：搜索历史和控制台体验

目标：

- 完善桌面控制台布局。
- 实现搜索页、历史页、设置页。
- 保存搜索会话、关键词、候选资源、评分结果。
- 支持从历史重新查看搜索结果。

主要任务：

- 实现 `movies` 表写入。
- 实现 `search_sessions` 表写入。
- 实现 `resources` 表写入。
- 实现 `GET /api/history/searches`。
- 实现 `GET /api/history/searches/{session_id}`。
- 前端实现历史记录列表。
- 前端实现历史详情页。
- 前端支持按同一影片重新搜索。

验收标准：

- 搜索完成后刷新页面，历史仍可查看。
- 历史详情展示当时的影片、关键词、主列表和可能相关列表。
- 重新搜索会创建新会话，不覆盖旧数据。

## 7. M5：115 Cookie、提交和任务进度

目标：

- 实现 115 Cookie 验证。
- 实现添加 magnet。
- 实现任务状态查询。
- 实现下载任务页。
- 保存文件名、大小、进度、失败原因。

主要任务：

- 编写 `probe_115` 探针。
- 验证 Cookie 可用性。
- 实现 `OfflineDownloadClient`。
- 实现 `POST /api/settings/115-cookie/verify`。
- 实现 `POST /api/downloads`。
- 实现 `GET /api/downloads`。
- 实现 `GET /api/downloads/{task_id}`。
- 实现 `POST /api/downloads/{task_id}/refresh`。
- 前端实现任务列表。
- 前端实现任务进度展示。
- 前端实现手动刷新和重新提交。

验收标准：

- 设置页能验证 Cookie。
- 资源能提交到 115。
- 任务页能展示进度、状态、文件名和大小。
- Cookie 失效时有明确提示。
- 任务失败时能保存失败原因，并允许重新提交。

## 8. M6：错误处理、测试和本机完整验收

目标：

- 补齐统一错误响应。
- 补齐单元测试和集成测试。
- 整理电影样例做人工验收。
- 完善 README 本机启动说明。

主要任务：

- 实现统一错误模型。
- 确认错误码覆盖 TMDB、BTDigg、115、数据库。
- 编写关键词生成测试。
- 编写 magnet 解析测试。
- 编写标签解析测试。
- 编写评分和分组测试。
- 编写敏感字段脱敏测试。
- 编写 SQLite 仓储测试。
- 准备 TMDB mock 响应。
- 准备 BTDigg fixture。
- 整理 10 到 20 个电影样例。

验收标准：

- 核心单元测试通过。
- TMDB mock、BTDigg fixture、SQLite 仓储测试通过。
- 至少 5 个代表性电影样例搜索结果合理。
- 从设置到搜索、排序、提交、任务进度、历史回看完整跑通。

## 9. M7：Docker 化

目标：

- 编写 Dockerfile 和 Docker Compose。
- 配置 SQLite 持久化目录。
- 配置前后端服务连接。
- 验证 Windows + WSL2 环境。

主要任务：

- 编写后端 Dockerfile。
- 编写前端 Dockerfile 或静态构建服务。
- 编写 `docker-compose.yml`。
- 挂载 SQLite 数据目录。
- 配置环境变量和默认路径。
- 验证服务启动顺序。
- 验证重启后数据保留。

验收标准：

- Docker Compose 能启动前后端。
- SQLite 数据重启后保留。
- 前端可访问后端。
- 核心功能与本机开发环境一致。

## 10. 推荐开发顺序

1. 先做 M0。
2. 再做 M1，确认 TMDB 可用。
3. 再做 M2，确认 BTDigg 可用。
4. 再做 M3，把搜索质量打磨出来。
5. 再做 M4，让历史和控制台体验稳定。
6. 再做 M5，接入 115 完整闭环。
7. 再做 M6，补测试和错误处理。
8. 最后做 M7 Docker 化。

## 11. 首批探针脚本

正式工程实现前，建议优先写三个探针：

`probe_tmdb.py`

- 输入片名和年份。
- 输出 TMDB 候选、详情、别名和关键词。
- 验证 Token 是否可用。

`probe_btdigg.py`

- 输入关键词。
- 输出 BTDigg 原始结果。
- 输出解析后的标题、magnet、info hash、大小和健康度。
- 保存 fixture。

`probe_115.py`

- 输入测试 magnet。
- 使用设置中的 115 Cookie。
- 验证 Cookie。
- 添加离线任务。
- 查询任务进度。

## 12. 实现完成定义

MVP 完成必须满足：

- 本机前后端可启动。
- 设置可保存和脱敏读取。
- TMDB 影片识别可用。
- BTDigg 搜索可用。
- 资源解析、评分、分组可用。
- 搜索历史可回看。
- 115 添加任务和进度查询可用。
- 下载历史可回看。
- 常见错误有明确提示。
- 核心测试通过。
- Docker Compose 有可用交付方案。
