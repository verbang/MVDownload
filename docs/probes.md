# 外部依赖探针记录

> 记录 TMDB、BTDigg、115 的探针日期、接口、输入、输出摘要和结论。

## TMDB

| 项目 | 结果 |
|------|------|
| 探针日期 | 2026-06-16 |
| Token 状态 | ✅ 有效（长度=239） |
| search/movie | ✅ 成功，3 条结果，第一条 tmdb_id=27205 |
| movie/{id} | ✅ 成功，标题=盗梦空间，原名=Inception，年份=2010 |
| alternative_titles | ✅ 成功，56 个别名 |
| 结论 | **TMDB API 完全可用，3/3 探针通过** |

## BTDigg

| 项目 | 结果 |
|------|------|
| 探针日期 | 2026-06-16 |
| 首页可访问性 | ✅ HTTP 200（通过 VPN） |
| JSON API (fmt=json) | ❌ HTTP 302 → 反爬虫验证页 |
| HTML 搜索页 | ❌ HTTP 302 → 反爬虫验证页 |
| 结论 | **BTDigg 有反爬虫保护，简单 HTTP 请求无法获取搜索结果** |

**详细说明：**
- 通过 VPN 可以访问 BTDigg 首页（HTTP 200）
- 但搜索接口会返回 302 重定向到验证页面（`thoseeducation.com`）
- 验证页面需要浏览器 JavaScript 执行才能通过，纯 HTTP 客户端无法绕过
- 这是 BTDigg 的反爬虫机制，不是网络封锁问题

**阻塞影响：** BTDigg 是 MVP 的主要资源搜索站，当前无法通过 API 直接获取搜索结果。

**解决方案：**
1. **方案 A（推荐）：使用 mock 数据继续开发** — 项目已有 fixture 机制，可以用模拟数据跑通完整搜索链路，不阻塞其他功能开发
2. **方案 B：使用浏览器自动化** — 通过 Playwright 等工具模拟真实浏览器访问，绕过反爬虫保护（增加复杂度）
3. **方案 C：替换为其他资源站** — 后续可考虑接入其他可访问的资源搜索站（如 TorrentGalaxy、1337x 等），但需要修改 Provider 实现
4. **方案 D：使用 BTDigg 的其他入口** — 可能存在镜像站或 API 端点未被保护，需要进一步调研

## 115

| 项目 | 结果 |
|------|------|
| 探针日期 | 2026-06-16 |
| Cookie 状态 | ✅ 有效（用户 ID=1983225） |
| 离线空间 | ✅ 60.71TB 可用 |
| 添加离线任务 | ✅ 成功（接口: `add_task_url`） |
| 查询任务列表 | ✅ 成功（接口: `task_lists`，1500 个任务） |
| 结论 | **115 离线下载接口完全可用** |

**已验证的 API 端点：**
- 用户信息: `my.115.com/?ct=ajax&ac=get_user_aq`
- 离线空间: `115.com/?ct=offline&ac=space`（获取 sign 和 time）
- 添加任务: `115.com/web/lixian/?ct=lixian&ac=add_task_url`（需要 sign + time）
- 任务列表: `115.com/web/lixian/?ct=lixian&ac=task_lists`（分页查询）

**注意事项：**
- 添加任务需要先从离线空间接口获取 `sign` 和 `time` 参数
- 重复添加同一 magnet 会返回 `errcode: 10008`（任务已存在）
- 任务状态字段: `status`（0=完成, 1=下载中, 2=失败）、`percentDone`（进度百分比）
