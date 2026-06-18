## Why

当前 AppShell.vue 侧边栏使用 Tailwind 默认灰色系（bg-gray-800、bg-blue-600），视觉效果较粗糙。已完成 demo2-soft.html 原型设计，需将该设计落地到 Vue 组件中，包括：柔和灰色配色方案、折叠/展开功能、改进的导航交互。需确保不影响后端 API 调用和路由功能。

## What Changes

- 更新 AppShell.vue 侧边栏颜色方案：从默认 gray 系改为自定义柔和灰色系
- 添加侧边栏折叠/展开功能（64px 折叠 ↔ 224px 展开）
- 更新导航项样式：去掉 emoji 图标，改用 SVG 图标；改善激活态样式
- 更新全局样式：body 字体改为微软雅黑、滚动条样式、页面过渡动画
- 添加 Tailwind 自定义颜色配置

## Capabilities

### New Capabilities
- `sidebar-collapse`: 侧边栏折叠/展开功能，支持图标-only模式和完整模式切换

### Modified Capabilities

## Impact

- **前端组件**: `AppShell.vue`（主要修改）、`style.css`（全局样式）
- **配置**: `tailwind.config.js`（新增自定义颜色）
- **后端**: 无影响
- **路由**: 无影响（路由配置不变）
- **依赖**: 无新增依赖
