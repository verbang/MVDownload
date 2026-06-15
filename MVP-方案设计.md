# MVDownload — 电影磁力链接离线下载工具 MVP 方案

## 1. 产品定位

MVDownload 是一个面向个人使用的本地 Web 控制台工具。用户输入电影名称和年份后，系统先通过 TMDB 校准影片身份，再以 BTDigg 作为第一目标资源站搜索磁力资源，按固定权重计算资源评分，并由用户手动选择资源提交到 115 网盘离线下载。

MVP 的优先级是搜索质量优先：先保证识别对电影、搜得准、排得合理。同时，115 下载闭环也属于 MVP 范围，需要支持添加 magnet、查询任务进度、展示文件名、大小、进度和失败原因。

产品边界：

- 工具只做资源发现、候选排序、用户确认后的离线任务提交和任务状态展示。
- 不自动判断内容版权归属。
- 实际使用应限于用户有权下载、备份或观看的内容。
- 项目定位为本地个人工具，不面向公网开放。

## 2. MVP 目标与成功标准

### 2.1 MVP 目标

- 将“找片源 -> 比较资源 -> 添加 115 离线下载 -> 查看任务进度”的流程收敛到一个本地 Web 控制台中。
- 支持中英日韩等多语言片名输入，并能通过 TMDB 统一到同一个影片实体。
- 第一版以 BTDigg 为必须优先验证和实现的资源站目标。
- 按固定权重对资源排序，并展示每个维度的分数明细。
- 区分高置信主列表和可能相关列表，降低误下载风险，同时保留边缘资源。
- 使用 115 Cookie 登录方式完成离线任务提交和任务进度查询。
- 保存完整搜索历史、候选资源快照、评分结果、用户选择和下载任务历史。
- 先保证本机开发环境完整跑通，再做 Docker Compose 交付化。

### 2.2 成功标准

- 用户能在设置页保存 TMDB Token、115 Cookie 和默认 115 保存目录。
- 用户输入 `电影名 + 年份` 后，能看到 TMDB 匹配候选和推荐结果。
- 用户确认影片后，系统能生成关键词并搜索 BTDigg。
- 候选资源能展示标题、magnet、info hash、画质、字幕/音轨、文件大小、健康度、来源和评分明细。
- 结果被分为高置信主列表和可能相关列表。
- 每条资源展示综合分、匹配度分、画质分、字幕/音轨分、健康度分、来源可信度分。
- 用户选择资源后，系统能提交到 115 离线下载。
- 下载任务页能展示 115 返回的文件名、大小、进度、状态和失败原因。
- 历史记录页能回看每次搜索、资源快照、评分结果和下载任务。
- 本机开发环境完整可用。
- Docker Compose 在功能闭环稳定后补齐。

## 3. 总体架构

MVP 采用本地 Web 控制台架构。

前端使用 Vue 3 + Tailwind CSS，做成桌面感控制台界面。左侧导航栏固定显示搜索、下载任务、历史记录、设置四个入口，右侧主内容区切换模块。第一版以桌面浏览器为主要目标，移动端只保证不崩坏，不做深度专项适配。

后端使用 Python + FastAPI，负责所有外部服务调用和核心业务逻辑。前端不直接访问 TMDB、BTDigg 或 115，避免浏览器跨域、凭据暴露和接口差异问题。

SQLite 是核心状态库，不只是缓存。它保存 UI 设置、TMDB Token、115 Cookie、搜索会话、候选资源、排序分数、用户选择和下载任务状态。敏感字段在前端脱敏展示，后端日志不得打印完整 Cookie、Token 和完整 magnet。

核心数据流：

```text
用户输入电影名和年份
  -> 后端调用 TMDB 识别影片
  -> 用户确认影片身份
  -> 后端生成搜索关键词
  -> 后端搜索 BTDigg
  -> 后端归一化资源、去重、解析标签
  -> 后端按固定权重评分
  -> 前端展示主列表和可能相关列表
  -> 用户选择资源提交下载
  -> 后端用 115 Cookie 创建离线任务
  -> 后端查询 115 任务进度
  -> 前端展示任务状态
  -> SQLite 保存搜索和下载历史
```

模块边界：

| 模块 | 职责 |
|---|---|
| Frontend Console | 展示控制台、处理交互、调用后端 API |
| API Layer | FastAPI 路由、请求校验、响应格式 |
| Movie Identity Service | TMDB 搜索、详情、别名、影片匹配置信度 |
| Search Query Service | 关键词生成、优先级、去重、缓存 |
| BTDigg Provider | 访问 BTDigg、解析原始搜索结果 |
| Resource Normalizer | 解析 magnet、info hash、画质、字幕、音轨、大小 |
| Ranking Engine | 固定权重评分，输出综合分和维度分数 |
| Download Service | 115 Cookie 登录、添加 magnet、查询任务进度 |
| Persistence Layer | SQLite 表、仓储、设置、历史记录 |
| Task Refresher | 刷新未完成下载任务状态 |

## 4. MVP 范围

### 4.1 MVP 包含

- 桌面控制台式前端。
- 设置页写入 SQLite。
- TMDB API 影片识别、详情获取和别名获取。
- 多候选影片确认。
- 搜索关键词生成。
- BTDigg 作为第一目标资源站。
- BTDigg 结果解析、magnet 提取和 info hash 去重。
- 资源标签解析。
- 固定权重排序。
- 高置信主列表和可能相关列表。
- 每条资源展示五维评分明细。
- 115 Cookie 保存和验证。
- 115 添加 magnet。
- 115 任务进度查询。
- 下载任务页。
- 搜索历史和下载历史。
- 本机开发环境启动。
- Docker Compose 后续交付化。

### 4.2 MVP 不包含

- 豆瓣截图 AI 识别。
- 多资源站插件市场。
- 排序权重自定义 UI。
- 多用户账号体系。
- 自动选择第一名资源下载。
- 批量下载。
- 复杂媒体库海报墙。
- 通知系统。
- 深度移动端适配。
- 公网访问和用户认证。

### 4.3 MVP 暂缓内容

- Playwright 通用反爬方案：仅在 115 或 BTDigg 确有必要时作为兜底。
- PT 站接入：PT 站涉及登录、站点规则、分享率和风控，后续独立设计。
- 多资源站统一插件生命周期：第一版只需要 BTDigg Provider，但内部接口应保持清晰。
- Docker 首阶段阻塞：功能闭环稳定后再 Docker 化。

## 5. 前端页面设计

MVP 使用桌面控制台布局。

左侧导航：

- 搜索
- 下载任务
- 历史记录
- 设置

### 5.1 搜索页

搜索页是主入口。

顶部输入：

- 电影名
- 年份
- 搜索按钮

搜索过程展示阶段：

- 正在识别影片
- 正在生成关键词
- 正在搜索 BTDigg
- 正在解析资源
- 正在评分排序

如果 TMDB 返回多个相近影片，先展示候选影片列表，用户必须确认其中一个，再进入 BTDigg 搜索。

候选影片字段：

- 片名
- 原名
- 年份
- 海报
- 简介摘要
- 匹配置信度
- 推荐理由

搜索完成后，展示影片卡片、关键词、主列表和可能相关列表。

### 5.2 资源结果区

结果分为两个列表，两个列表都完整显示，不使用折叠隐藏。

主列表：高置信资源。资源标题或文件列表能明确匹配目标影片，且年份不冲突。

可能相关列表：低置信或信息不足资源。例如只命中部分标题、缺少年份、疑似合集、年份冲突但标题高度相似等。

每条资源展示：

- 资源标题
- 来源：BTDigg
- 文件大小
- 画质标签
- 字幕/音轨标签
- 健康度
- 综合分
- 匹配度分数
- 画质分数
- 字幕/音轨分数
- 健康度分数
- 来源可信度分数
- info hash 短码
- 可能相关原因
- 提交到 115 按钮

### 5.3 下载任务页

下载任务页展示用户通过 MVDownload 提交过的 115 离线任务，不要求展示 115 账号中所有历史任务。

任务字段：

- 电影名
- 资源标题
- 文件名
- 文件大小
- 保存目录
- 进度百分比
- 状态
- 失败原因
- 创建时间
- 最后更新时间
- 手动刷新按钮
- 重新提交按钮

### 5.4 历史记录页

历史记录页展示搜索历史和下载历史。

搜索历史字段：

- 用户输入片名
- 用户输入年份
- TMDB 匹配电影
- 搜索到的资源数量
- 高置信数量
- 可能相关数量
- 是否提交下载
- 创建时间

点击某次搜索后，展示当时保存的影片快照、关键词、候选资源、分组和评分结果。重新搜索同一影片时创建新的搜索会话，不覆盖旧记录。

### 5.5 设置页

设置页直接写入 SQLite。

配置项：

- TMDB Access Token
- 115 Cookie
- 默认 115 保存目录
- BTDigg 请求超时时间
- 搜索缓存时间
- 下载任务刷新间隔

敏感字段展示规则：

- TMDB Token 默认只显示前 6 位和后 4 位，中间用星号。
- 115 Cookie 默认完全隐藏，只显示是否已配置和最后更新时间。
- 保存新值时前端提交完整值，后端保存。
- 后端日志不打印敏感字段。

## 6. 核心业务流程

### 6.1 影片识别流程

用户输入电影名和年份后，前端调用 `POST /api/movies/identify`。

后端调用 TMDB 搜索接口，结合年份、标题相似度、原名、译名、热度计算匹配置信度。

如果最高置信结果足够高，并且没有多个相近候选，后端返回推荐影片，前端仍展示推荐结果供用户确认。

如果存在多个相近候选，前端展示候选列表，用户必须手动选择其中一个。

用户确认影片后，前端调用 `POST /api/searches` 创建搜索会话。

### 6.2 资源搜索流程

后端创建 `search_session`，保存用户输入、TMDB ID 和确认后的影片快照。

执行步骤：

1. 从 TMDB 影片详情和别名生成关键词。
2. 按优先级搜索 BTDigg。
3. 解析 BTDigg 原始结果。
4. 提取标题、magnet、info hash、大小、健康度、文件列表和详情页。
5. 用 info hash 去重。
6. 解析画质、字幕、音轨、片源、HDR、Remux 等标签。
7. 用资源标题、文件名、年份和 TMDB 影片名计算匹配度。
8. 按固定权重计算综合分和分数明细。
9. 按匹配置信度分为主列表、可能相关列表和 rejected。
10. 保存所有候选资源、分数明细和原始数据到 SQLite。
11. 返回搜索会话 ID 和排序后的资源列表。

### 6.3 下载流程

用户点击资源条目的“提交到 115”。

前端调用 `POST /api/downloads`，传入 `resource_id` 和可选保存目录。

后端读取资源 magnet 和设置中的 115 Cookie，调用 115 下载服务添加离线任务。

提交成功后，后端创建或更新 `download_task`，记录 115 返回任务 ID、资源 ID、电影 ID、初始状态、文件名、大小和进度。

提交失败时，后端创建 `failed` 任务并保存错误信息，方便历史排查和重新提交。

### 6.4 任务刷新流程

任务页打开时，前端定时请求后端任务列表。

后端刷新未完成任务，或提供手动刷新接口。

MVP 推荐先实现“用户访问任务页时刷新 + 手动刷新按钮”，再补后台轮询器。

每次刷新后写入 SQLite：

- 状态
- 进度
- 文件名
- 文件大小
- 失败原因
- 最后更新时间
- 过滤敏感字段后的原始响应

连续刷新失败 3 次后，任务状态标记为 `unknown`，但保留最后一次成功状态。

## 7. TMDB 影片身份校准

TMDB 是影片身份的主数据源，用于解决多语言片名、同名电影和年份歧义。

MVP 调用链路：

1. `search/movie`：按用户输入片名和年份搜索。
2. `movie/{id}`：获取原名、译名、发行年份、海报、评分、简介。
3. `movie/{id}/alternative_titles`：获取更多地区标题，用于关键词生成。

匹配置信度考虑：

- 年份一致
- 原名完整匹配
- 本地化标题完整匹配
- 别名匹配
- 标题相似度
- TMDB 热度

如果 TMDB 返回多个接近结果，前端必须让用户选择，不静默选择低置信结果。

## 8. 搜索关键词生成

关键词生成要少而准，避免对 BTDigg 造成过量请求。

关键词优先级：

| 优先级 | 关键词形式 | 示例 |
|---|---|---|
| P0 | 原名 + 年份 | `Inception 2010` |
| P0 | 中文名 + 年份 | `盗梦空间 2010` |
| P1 | 原名 | `Inception` |
| P1 | 中文名 | `盗梦空间` |
| P2 | 去标点原名 + 年份 | `Mission Impossible 1996` |
| P2 | TMDB 高价值别名 + 年份 | 来自 alternative titles |

限制：

- 单次搜索最多 6 个关键词。
- BTDigg 并发数默认 2。
- 同一关键词在缓存时间内复用结果。
- 如果 P0 关键词已经获得不少于 10 条主列表资源，可停止低优先级搜索。

## 9. BTDigg 资源站适配

BTDigg 是 MVP 必须优先验证和实现的资源站目标。只有在明确验证失败后，才讨论替代资源站。

Provider 接口：

```python
class ResourceProvider:
    name: str

    async def search(self, query: str) -> list[RawResource]:
        ...
```

统一输出字段：

| 字段 | 必填 | 说明 |
|---|---|---|
| `provider` | 是 | 固定为 `btdigg` |
| `title` | 是 | 资源站标题 |
| `magnet_uri` | 是 | 磁力链接 |
| `info_hash` | 是 | 从 magnet 解析出的 hash |
| `size_bytes` | 否 | 文件大小 |
| `seeders` | 否 | 做种人数或热度 |
| `files` | 否 | 文件列表 |
| `published_at` | 否 | 发布时间 |
| `detail_url` | 否 | 来源详情页 |
| `raw` | 是 | 原始结果 |

BTDigg 风险：

- 当前可访问域名、搜索接口、页面结构和 magnet 提取方式必须通过探针验证。
- 如果 BTDigg 没有稳定接口或网页结构频繁变化，记录为 MVP 阻塞风险。
- 不把通用 Playwright 反爬作为默认路径。

## 10. 资源归一化、去重与解析

归一化流程：

1. 解析 magnet，提取 `info_hash`。
2. 以 `info_hash` 去重。
3. 解析标题和文件列表。
4. 提取画质、字幕、音轨、片源、HDR、Remux、编码等标签。
5. 判断资源与 TMDB 影片是否匹配。
6. 计算分数。

必须解析：

- info hash
- 画质标签
- 字幕/音轨标签
- 文件大小
- magnet 有效性
- 资源标题规范化文本

尽量解析：

- 片源：BluRay、WEB-DL、WEBRip、BDRip、Remux
- 编码：H.264、H.265、HEVC、AV1
- HDR：HDR10、Dolby Vision
- 发布组
- 文件列表
- 发布时间
- seeders 或热度

基础标签规则：

| 标签 | 识别关键词 |
|---|---|
| 4K | `2160p`, `4K`, `UHD` |
| 1080p | `1080p`, `FHD`, `BluRay 1080` |
| 720p | `720p` |
| Remux | `REMUX`, `BluRay Remux` |
| HDR | `HDR`, `HDR10`, `DV`, `Dolby Vision` |
| 中文字幕 | `中字`, `中文字幕`, `CHS`, `CHT`, `Chinese`, `简繁` |
| 国粤音轨 | `国语`, `粤语`, `Mandarin`, `Cantonese` |

去重规则：

- 优先用 info hash 去重。
- 相同 info hash 只保留一个资源记录，但可在 `raw_json` 里保存重复来源信息。
- magnet 不含标准 `btih` 时标记解析失败，不进入前端列表。
- 同标题但不同 info hash 不去重，因为可能是不同版本。

## 11. 排序、评分与分组

MVP 按固定权重排序，不提供 UI 自定义权重。

权重：

| 维度 | 权重 | 说明 |
|---|---:|---|
| 匹配度 | 30% | 资源标题或文件列表是否匹配目标影片和年份 |
| 画质 | 30% | 4K、1080p、720p、Remux、片源质量 |
| 字幕/音轨 | 20% | 中文字幕、国粤音轨、多音轨 |
| 健康度 | 10% | seeders、热度；缺失时给中性分 |
| 来源可信度 | 10% | MVP 单站点固定分 |

综合分公式：

```text
total_score =
  match_score * 0.30 +
  quality_score * 0.30 +
  subtitle_audio_score * 0.20 +
  health_score * 0.10 +
  provider_score * 0.10
```

每个维度范围是 0 到 100，综合分保留 1 位小数。

### 11.1 匹配度

- 完整命中 TMDB 原名、译名、常见别名之一，并且年份一致：90 到 100。
- 完整命中片名但缺少年份，且没有冲突词：75 到 89。
- 命中常见别名或去标点标题，年份一致：70 到 89。
- 只命中部分片名，或标题很短导致歧义：40 到 69。
- 年份冲突但片名高度相似：20 到 49。
- 标题不相似：0 到 19。

### 11.2 画质

- 2160p、4K、UHD：90。
- 1080p、FHD：75。
- 720p：55。
- 未知画质：40。
- 480p 或更低：30。
- CAM、TC、TS、抢先版：最高不超过 30。
- Remux 加 10，上限 100。
- BluRay、BDRip、WEB-DL 加 5，上限 100。
- HDR、HDR10、Dolby Vision 加 5，上限 100。

### 11.3 字幕/音轨

- 明确中文字幕、中字、CHS、CHT、Chinese：90。
- 明确中英双字、简繁字幕：95。
- 国语、粤语、Mandarin、Cantonese：加 10，上限 100。
- 多音轨但不明确中文：70。
- 未知字幕音轨：50。
- 明确无字幕、无中字、RAW：30。
- 如果同时出现冲突信息，无法判断时给 50，并在理由中标注冲突。

### 11.4 健康度

- 如果 BTDigg 返回 seeders 或热度，使用 `log(seeders + 1)` 标准化。
- 当前搜索结果中最高 seeders 对应 100。
- 0 seeders 对应 20。
- 缺失 seeders 时给 50。
- 如果 BTDigg 完全不返回健康度字段，所有资源健康度统一为 50，前端显示“健康度未知”。

### 11.5 来源可信度

- MVP 只有 BTDigg，默认来源可信度 60。
- 如果结果缺少 magnet 或 info hash，资源无效，不参与排序。
- 后续加入更多资源站后，再扩展 provider_score。

### 11.6 分组规则

主列表 `primary`：

- `match_score >= 70`。
- 没有明确年份冲突。

可能相关 `possible`：

- `match_score >= 40` 且 `< 70`。
- 或信息不足但 magnet 有效。
- 或缺少年份、疑似合集、只命中部分标题、年份冲突但标题高度相似。

不展示 `rejected`：

- `match_score < 40`。
- 或明确是其他电影。

`rejected` 默认不在前端展示，但可在历史详情中保留数量统计和调试数据。

评分输出示例：

```json
{
  "score_total": 86.5,
  "score_breakdown": {
    "match": 95,
    "quality": 85,
    "subtitle_audio": 90,
    "health": 50,
    "provider": 60
  },
  "score_reasons": {
    "match": ["原名命中", "年份一致"],
    "quality": ["1080p", "BluRay"],
    "subtitle_audio": ["中文字幕"],
    "health": ["BTDigg 未提供 seeders，使用中性分"],
    "provider": ["BTDigg 默认可信度"]
  }
}
```

## 12. 115 网盘接入

MVP 使用 115 Cookie 登录。用户在设置页手动填写 115 Cookie，后端保存到 SQLite。后端调用 115 相关接口时统一从设置表读取 Cookie。

115 模块目标：

- 添加 magnet 到 115 离线下载。
- 保存 115 返回的任务 ID 或可追踪标识。
- 查询任务状态。
- 展示文件名、文件大小、下载进度、完成状态、失败原因。
- 保存任务历史。

统一接口：

```python
class OfflineDownloadClient:
    async def add_magnet(self, magnet_uri: str, save_dir: str | None) -> AddTaskResult:
        ...

    async def get_task(self, provider_task_id: str) -> RemoteTaskStatus:
        ...

    async def list_tasks(self) -> list[RemoteTaskStatus]:
        ...
```

实现优先级：

1. 使用可用的 Python 115 SDK 或可验证的 115 网页接口封装。
2. 如果 SDK 只能添加任务但不能查进度，则添加任务用 SDK，查询任务用网页接口。
3. 如果接口方式不稳定，再考虑 Playwright 浏览器自动化。

Cookie 验证：

- 设置页保存 Cookie 后，前端调用后端验证接口。
- 后端尝试请求 115 用户信息或任务列表接口。
- 验证成功则保存最后验证时间。
- 验证失败返回明确错误：Cookie 过期、格式错误、网络失败或接口变更。

任务状态：

| 状态 | 说明 |
|---|---|
| `submitted` | 已提交，但还没有进度详情 |
| `downloading` | 115 已开始离线下载或正在转存 |
| `completed` | 任务完成 |
| `failed` | 任务失败 |
| `unknown` | 接口返回异常、字段缺失或临时无法查询 |

重新提交规则：

- 只有 `failed` 或 `unknown` 任务可以重新提交。
- 重新提交不会覆盖旧任务，而是创建新的 `download_task`。
- 如果是 Cookie 失效，前端提示先去设置页更新 Cookie。

## 13. 数据模型

### 13.1 `settings`

| 字段 | 类型 | 说明 |
|---|---|---|
| `key` | text | 配置键，主键 |
| `value` | text | 配置值 |
| `is_secret` | integer | 是否敏感 |
| `updated_at` | datetime | 更新时间 |

配置键：

- `tmdb_access_token`
- `115_cookie`
- `default_save_dir`
- `btdigg_timeout_seconds`
- `search_cache_ttl_seconds`
- `download_refresh_interval_seconds`

### 13.2 `movies`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | text | 本地 ID |
| `tmdb_id` | integer | TMDB ID |
| `title` | text | TMDB 标题 |
| `original_title` | text | 原名 |
| `localized_title` | text | 本地化标题 |
| `year` | integer | 年份 |
| `poster_url` | text | 海报 |
| `overview` | text | 简介 |
| `raw_json` | text | TMDB 原始详情 |
| `created_at` | datetime | 创建时间 |

### 13.3 `search_sessions`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | text | 搜索会话 ID |
| `query_title` | text | 用户输入片名 |
| `query_year` | integer | 用户输入年份 |
| `movie_id` | text | 关联本地 movie |
| `status` | text | `identifying`、`searching`、`completed`、`failed` |
| `keywords_json` | text | 本次使用关键词 |
| `error_message` | text | 失败原因 |
| `created_at` | datetime | 创建时间 |
| `completed_at` | datetime | 完成时间 |

### 13.4 `resources`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | text | 资源 ID |
| `session_id` | text | 搜索会话 ID |
| `provider` | text | 固定为 `btdigg` |
| `title` | text | 资源标题 |
| `magnet_uri` | text | 完整 magnet |
| `info_hash` | text | 去重 hash |
| `size_bytes` | integer | 文件大小 |
| `seeders` | integer | 做种数，可能为空 |
| `files_json` | text | 文件列表 |
| `tags_json` | text | 解析标签 |
| `match_group` | text | `primary`、`possible`、`rejected` |
| `score_total` | real | 综合分 |
| `score_breakdown_json` | text | 各维度分数 |
| `score_reasons_json` | text | 评分理由 |
| `detail_url` | text | 来源详情页 |
| `raw_json` | text | 原始结果 |
| `created_at` | datetime | 创建时间 |

### 13.5 `download_tasks`

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | text | 本地任务 ID |
| `resource_id` | text | 关联资源 |
| `movie_id` | text | 关联影片 |
| `provider` | text | 固定为 `115` |
| `provider_task_id` | text | 115 返回任务 ID |
| `save_dir` | text | 保存目录 |
| `status` | text | `submitted`、`downloading`、`completed`、`failed`、`unknown` |
| `progress` | real | 0 到 100 |
| `file_name` | text | 115 返回文件名 |
| `size_bytes` | integer | 文件大小 |
| `error_message` | text | 失败原因 |
| `last_raw_json` | text | 过滤敏感字段后的最后一次 115 响应 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |
| `completed_at` | datetime | 完成时间 |

## 14. API 草案

### 14.1 设置 API

`GET /api/settings`

返回所有配置的脱敏状态。敏感字段不返回完整值，只返回是否已配置、更新时间和脱敏预览。

`PUT /api/settings`

保存配置，允许前端提交 TMDB Token、115 Cookie、默认目录和刷新间隔。

`POST /api/settings/115-cookie/verify`

验证 115 Cookie 是否可用。

### 14.2 影片识别 API

`POST /api/movies/identify`

请求：

```json
{
  "title": "盗梦空间",
  "year": 2010
}
```

响应：

```json
{
  "candidates": [
    {
      "tmdb_id": 27205,
      "title": "Inception",
      "localized_title": "盗梦空间",
      "year": 2010,
      "poster_url": "https://...",
      "confidence": 96,
      "reason": "年份一致，中文名和原名匹配"
    }
  ],
  "recommended_tmdb_id": 27205
}
```

### 14.3 搜索 API

`POST /api/searches`

请求：

```json
{
  "query_title": "盗梦空间",
  "query_year": 2010,
  "tmdb_id": 27205
}
```

响应：

```json
{
  "session_id": "search_123",
  "status": "completed",
  "movie": {},
  "keywords": ["Inception 2010", "盗梦空间 2010"],
  "resources": {
    "primary": [],
    "possible": []
  }
}
```

`GET /api/searches/{session_id}`

返回搜索会话、影片快照、关键词和资源列表。

### 14.4 历史 API

`GET /api/history/searches`

返回搜索历史摘要。

`GET /api/history/searches/{session_id}`

返回某次搜索完整快照。

### 14.5 下载 API

`POST /api/downloads`

请求：

```json
{
  "resource_id": "res_123",
  "save_dir": "/Movies"
}
```

响应：

```json
{
  "task_id": "task_123",
  "status": "submitted",
  "provider_task_id": "115_task_id"
}
```

`GET /api/downloads`

返回下载任务列表，默认按更新时间倒序。

`GET /api/downloads/{task_id}`

返回单个任务状态。

`POST /api/downloads/{task_id}/refresh`

立即查询 115 并更新任务状态。

### 14.6 统一错误响应

```json
{
  "error": {
    "code": "BTDIGG_UNAVAILABLE",
    "message": "BTDigg 暂时不可用，请稍后重试",
    "detail": "请求超时"
  }
}
```

敏感信息不得出现在 `detail` 中。

## 15. 错误处理

错误处理原则：

- 所有外部依赖错误都要变成用户能理解的状态。
- 所有失败尽量保存到 SQLite，方便历史回看和排查。
- 单条资源解析失败不能导致整次搜索失败。
- 单个任务刷新失败不能抹掉最后一次成功状态。
- 敏感信息不能出现在前端错误详情、后端日志或 `last_raw_json` 中。

错误码建议：

| 错误码 | 说明 |
|---|---|
| `SETTINGS_MISSING_TMDB_TOKEN` | 缺少 TMDB Token |
| `TMDB_UNAUTHORIZED` | TMDB Token 无效 |
| `TMDB_RATE_LIMITED` | TMDB 请求限流 |
| `TMDB_NO_MATCH` | 没有找到可信影片 |
| `BTDIGG_UNAVAILABLE` | BTDigg 不可访问 |
| `BTDIGG_PARSE_FAILED` | BTDigg 页面或接口结构变化 |
| `RESOURCE_PARSE_FAILED` | 单条资源解析失败 |
| `115_COOKIE_MISSING` | 缺少 115 Cookie |
| `115_COOKIE_INVALID` | 115 Cookie 无效或过期 |
| `115_ADD_TASK_FAILED` | 添加离线任务失败 |
| `115_REFRESH_FAILED` | 刷新任务状态失败 |
| `DATABASE_ERROR` | 数据库读写失败 |
| `UNKNOWN_ERROR` | 未知错误 |

## 16. 配置与安全

设置页写入 SQLite，不依赖 `.env` 作为主要配置入口。

建议默认配置：

| 配置 | 默认值 |
|---|---|
| `btdigg_timeout_seconds` | 15 |
| `search_cache_ttl_seconds` | 600 |
| `download_refresh_interval_seconds` | 20 |
| `default_save_dir` | `/Movies` |

安全要求：

- 不把 TMDB Token 和 115 Cookie 写入 Git。
- 数据库文件默认只用于本机。
- 后端日志不打印完整 magnet、Token、Cookie。
- 外部请求必须设置超时。
- 搜索请求有并发限制和缓存。
- `last_raw_json` 保存前过滤账号、Cookie、token 等字段。
- 如果未来开放公网访问，必须先增加认证和更严格的密钥管理。

## 17. 测试策略

单元测试：

- 关键词生成。
- magnet info hash 解析。
- 资源标题标签解析。
- 匹配度评分。
- 画质评分。
- 字幕/音轨评分。
- 健康度标准化。
- 分组规则。
- 敏感字段脱敏。

集成测试：

- TMDB 客户端使用 mock 响应。
- BTDigg Provider 使用保存的 HTML 或 JSON fixture。
- 115 Client 先做接口 mock，再用手动探针验证真实 Cookie。
- SQLite 仓储测试搜索会话、资源、任务历史可写可读。

端到端手动验收：

1. 设置 TMDB Token 和 115 Cookie。
2. 搜索一部中文片名电影。
3. 确认 TMDB 影片。
4. 查看主列表和可能相关列表。
5. 检查每条资源的五维分数。
6. 提交一个资源到 115。
7. 查看任务页进度。
8. 刷新任务状态。
9. 回到历史记录查看这次搜索和下载。

测试样例建议：

- 《盗梦空间》2010：中英文片名、资源多。
- `Inception` 2010：英文输入同一电影。
- 《英雄》2002：中文短标题，容易混淆。
- `Dune` 2021：同名/系列资源多。
- 《千与千寻》2001：日文动画、多语言标题。
- 一部冷门老片：验证资源少时的可能相关列表。

## 18. 风险与验证顺序

| 风险 | 影响 | 验证方式 | 决策 |
|---|---|---|---|
| TMDB Token 或接口不可用 | 无法保证搜索质量 | 最小探针验证搜索、详情、别名接口 | 第一优先级验证 |
| BTDigg 不可访问或结构变化 | 搜索链路不可用 | 写探针验证域名、搜索、分页、magnet 提取 | BTDigg 是第一目标，失败后记录阻塞 |
| 115 Cookie 或接口不稳定 | 下载闭环不可用 | 单独脚本验证 Cookie、添加 magnet、查询进度 | 必须进入 MVP |
| 公开站缺少 seeders | 健康度无法评分 | 健康度缺失给中性分 | 不阻塞排序 |
| Python/Node 版本过新 | 依赖安装失败 | 锁定稳定版本 | 不追新版本 |
| Docker 环境差异 | 启动和 Playwright 依赖复杂 | 本机闭环稳定后再 Docker 化 | 不作为首阶段阻塞 |
| 法律与站点规则风险 | 项目不可持续 | 明确个人合法使用边界，遵守站点规则 | 不做绕过型能力 |

优先验证顺序：

1. TMDB Token 是否可用。
2. BTDigg 是否能稳定搜索并提取 magnet。
3. 资源解析和排序是否符合样例预期。
4. 115 Cookie 是否能验证、添加 magnet、查询进度。
5. 本机完整闭环是否可用。
6. Docker Compose 是否能稳定启动。

## 19. 技术栈

| 层 | 选择 | 理由 |
|---|---|---|
| 后端 | Python + FastAPI | 适合 API、异步爬取和 115 接入 |
| 前端 | Vue 3 + Tailwind CSS | 适合桌面控制台和快速迭代 |
| 数据库 | SQLite | 零配置，适合个人本地工具 |
| HTTP 客户端 | httpx | 异步请求、超时和重试易控制 |
| 浏览器自动化 | Playwright | 仅作为必要兜底 |
| 部署 | Docker Compose | 功能稳定后的交付目标 |

开发环境建议：

- Python 使用稳定版本，例如 3.12 或 3.13。
- Node.js 使用 LTS 版本，例如 22 LTS。
- Docker Desktop + WSL2 作为后续交付化环境。

## 20. 最终 MVP 验收清单

- 能在设置页保存 TMDB Token、115 Cookie 和默认保存目录。
- 能验证 115 Cookie。
- 能识别用户输入的电影和年份。
- 能让用户确认 TMDB 候选影片。
- 能用确认后的影片生成关键词。
- 能从 BTDigg 获取资源。
- 能解析 magnet、info hash、画质、字幕/音轨、大小。
- 能按固定权重输出综合分和五维分数。
- 能区分主列表和可能相关列表。
- 能保存完整搜索历史。
- 能提交资源到 115。
- 能展示 115 下载任务进度。
- 能保存下载任务历史。
- 能处理 TMDB、BTDigg、115 的常见失败。
- 本机开发环境完整可用。
- Docker Compose 后续可一键启动。
