## Context

当前 AppShell.vue 侧边栏使用 Tailwind 默认灰色系（bg-gray-800、bg-blue-600），使用 emoji 作为图标。已完成 demo2-soft.html 原型，定义了柔和灰色配色方案、SVG 图标、折叠/展开功能。需要将原型设计迁移到 Vue 组件中。

关键文件：
- `frontend/src/components/AppShell.vue` — 侧边栏布局组件（主要修改）
- `frontend/src/style.css` — 全局样式
- `tailwind.config.js` — Tailwind 配置（需新增自定义颜色）
- `demo2-soft.html` — 设计参考原型

## Goals / Non-Goals

**Goals:**
- 将 demo2-soft.html 的侧边栏样式完整迁移到 AppShell.vue
- 添加折叠/展开功能（64px ↔ 224px）
- 使用 SVG 图标替换 emoji
- 更新全局样式（字体、滚动条）
- 保持所有路由功能和页面交互不变

**Non-Goals:**
- 不修改后端 API
- 不修改路由配置
- 不修改各页面组件（SearchView、DownloadsView 等）
- 不添加新的 npm 依赖

## Decisions

### 1. 颜色配置方式
**决定**: 在 `tailwind.config.js` 中添加自定义颜色 token

**理由**: 使用 Tailwind 的 `extend.colors` 可以让自定义颜色与 Tailwind 工具类无缝集成，保持一致性。避免在组件中硬编码颜色值。

**替代方案**: 使用 CSS 变量 — 但会增加额外的抽象层，且与 Tailwind 工具类集成不如原生方式。

### 2. 折叠状态管理
**决定**: 使用 Vue `ref` 管理折叠状态，通过动态 class 绑定切换样式

**理由**: Vue 的响应式系统天然适合这种 UI 状态管理，无需引入额外状态库。折叠状态仅影响 UI 展示，不涉及业务逻辑。

**替代方案**: 使用 CSS :has() 选择器 — 兼容性较差，且不利于后续扩展。

### 3. 图标方案
**决定**: 使用内联 SVG 替换 emoji

**理由**: SVG 图标可以精确控制大小、颜色、描边宽度，与 Tailwind 工具类完美配合。emoji 在不同操作系统上渲染效果不一致。

### 4. 过渡动画
**决定**: 使用 CSS transition 处理宽度变化，Vue 的 `<Transition>` 处理页面切换

**理由**: CSS transition 性能更好，Vue Transition 用于处理条件渲染的进入/离开动画。

## Risks / Trade-offs

- **折叠状态持久化**: 当前设计不持久化折叠状态（刷新后重置为展开）。如果需要持久化，可后续添加 localStorage 存储。
- **响应式适配**: 当前设计未考虑移动端适配，侧边栏在小屏幕上可能占用过多空间。可后续添加响应式断点。
- **图标一致性**: 从 emoji 到 SVG 的迁移可能影响部分用户习惯，但 SVG 提供更一致的视觉体验。
