# MVDownload

电影磁力链接离线下载工具 — 本地 Web 控制台。

输入电影名称，自动通过 TMDB 校准影片身份，从 BTDigg 搜索磁力资源，智能评分排序后一键提交到 115 网盘离线下载。Python FastAPI 后端 + Vue 3 前端 + SQLite 数据库，开箱即用。

## 功能特点

- 🎬 **TMDB 影片识别** — 支持中英日韩多语言，自动匹配影片信息
- 🔍 **BTDigg 资源搜索** — 以 BTDigg 为主要资源站搜索磁力资源
- ⭐ **五维智能评分** — 匹配度、画质、字幕/音轨、健康度、来源可信度
- 📥 **115 离线下载** — 提交资源到 115 网盘离线下载
- 📊 **下载任务追踪** — 查看下载任务进度、文件名、大小、状态
- 📜 **搜索历史回看** — 保存完整搜索历史、资源快照、评分结果和下载历史

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 22 LTS
- 115 网盘账号（用于离线下载）
- TMDB API Token（免费申请：https://www.themoviedb.org/settings/api）

### 安装

**后端：**

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

pip install httpx aiosqlite pydantic fastapi uvicorn
```

**前端：**

```bash
cd frontend
npm install
```

### 启动

后端（在一个终端）：

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

前端（在另一个终端）：

```bash
cd frontend
npm run dev
```

然后浏览器打开 http://localhost:5173

### Docker 方式启动（可选）

```bash
docker compose up -d
```

前端访问 http://localhost，后端 API 在 http://localhost:8000。

SQLite 数据通过 `data/` 目录挂载持久化，重启后数据保留。

## 配置说明

启动后进入设置页面（http://localhost:5173/settings），配置以下项：

- **TMDB Access Token** — 从 https://www.themoviedb.org/settings/api 获取，免费注册即可申请
- **115 Cookie** — 从浏览器登录 115 后，按 F12 打开开发者工具，在网络标签中复制请求 Cookie
- **默认保存目录** — 115 网盘中的保存路径（注意：115 离线下载固定存到「云下载」目录，此设置暂不生效）

## 使用流程

1. 在搜索页输入电影名称和年份
2. 从 TMDB 候选中确认正确的影片
3. 等待搜索完成，查看主列表和可能相关列表
4. 选择满意的资源，点击"提交到 115"
5. 在下载页查看任务进度
6. 在历史页回看过往搜索

## 项目结构

```
MVDownload/
├── backend/          — FastAPI 后端（API、评分算法、外部服务对接）
│   ├── app/
│   │   ├── main.py          — 应用入口
│   │   ├── routers/         — API 路由
│   │   ├── services/        — 业务逻辑（TMDB、BTDigg、115、评分）
│   │   ├── models/          — 数据模型
│   │   └── database.py      — SQLite 数据库初始化
│   └── requirements.txt
├── frontend/         — Vue 3 前端
│   ├── src/
│   │   ├── views/           — 页面组件
│   │   ├── components/      — 通用组件
│   │   └── api/             — 后端 API 调用
│   └── package.json
├── data/             — SQLite 数据库文件
└── docs/             — 项目文档
```

## 开发计划

- [x] M0: 项目骨架和本机开发环境
- [x] M1: TMDB 影片识别
- [x] M2: 资源核心算法（评分、排序、分组）
- [x] M3: BTDigg 资源搜索 Provider
- [x] M4: 搜索编排和搜索 API
- [x] M5: 前端搜索体验
- [x] M6: 搜索历史回看
- [x] M7: 115 离线下载闭环
- [ ] M8: 全链路验收
- [ ] M9: Docker Compose 交付化

## 产品定位

本工具面向个人使用，不面向公网开放。请确保仅用于下载、备份或观看您有权访问的内容。

## License

MIT
