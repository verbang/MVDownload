# MVDownload

电影磁力链接离线下载工具 - 本地 Web 控制台

## 功能特点

- 🎬 **影片识别** - 通过 TMDB 校准影片身份，支持中英日韩多语言
- 🔍 **资源搜索** - 以 BTDigg 为主要资源站搜索磁力资源
- ⭐ **智能排序** - 五维评分系统（匹配度、画质、字幕/音轨、健康度、来源可信度）
- 📥 **115离线下载** - 提交资源到115网盘离线下载
- 📊 **任务追踪** - 查看下载任务进度、文件名、大小、状态
- 📜 **历史记录** - 保存完整搜索历史、资源快照、评分结果和下载历史

## 技术栈

- **前端**: Vue 3 + Tailwind CSS
- **后端**: Python + FastAPI
- **数据库**: SQLite
- **外部服务**: TMDB API、BTDigg、115网盘

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 22 LTS
- Docker Desktop + WSL2（可选）

### 安装

```bash
# 克隆仓库
git clone https://github.com/your-username/MVDownload.git
cd MVDownload

# 后端
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 前端
cd ../frontend
npm install
```

### 启动

```bash
# 后端
cd backend
uvicorn main:app --reload

# 前端
cd frontend
npm run dev
```

## 产品定位

本工具面向个人使用，不面向公网开放。请确保仅用于下载、备份或观看您有权访问的内容。

## 开发计划

- [x] M0: 项目骨架和本机开发环境
- [ ] M1: TMDB 影片识别
- [ ] M2: BTDigg 探针和 Provider
- [ ] M3: 资源解析、排序和分组
- [ ] M4: 搜索历史和控制台体验
- [ ] M5: 115 Cookie、提交和任务进度
- [ ] M6: 错误处理、测试和本机完整验收
- [ ] M7: Docker 化

## License

MIT
