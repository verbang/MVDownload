<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()

const isCollapsed = ref(false)

const toggleSidebar = () => {
  isCollapsed.value = !isCollapsed.value
}

const navItems = [
  {
    name: 'search',
    label: '搜索资源',
    icon: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>',
  },
  {
    name: 'downloads',
    label: '下载任务',
    icon: '<path d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3"/>',
  },
  {
    name: 'history',
    label: '历史记录',
    icon: '<path d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z"/>',
  },
  {
    name: 'settings',
    label: '设置',
    icon: '<path d="M9.594 3.94c.09-.542.56-.94 1.11-.94h2.593c.55 0 1.02.398 1.11.94l.213 1.281c.063.374.313.686.645.87.074.04.147.083.22.127.325.196.72.257 1.075.124l1.217-.456a1.125 1.125 0 011.37.49l1.296 2.247a1.125 1.125 0 01-.26 1.431l-1.003.827c-.293.241-.438.613-.43.992a7.723 7.723 0 010 .255c-.008.378.137.75.43.991l1.004.827c.424.35.534.955.26 1.43l-1.298 2.247a1.125 1.125 0 01-1.369.491l-1.217-.456c-.355-.133-.75-.072-1.076.124a6.47 6.47 0 01-.22.128c-.331.183-.581.495-.644.869l-.213 1.281c-.09.543-.56.94-1.11.94h-2.594c-.55 0-1.019-.398-1.11-.94l-.213-1.281c-.062-.374-.312-.686-.644-.87a6.52 6.52 0 01-.22-.127c-.325-.196-.72-.257-1.076-.124l-1.217.456a1.125 1.125 0 01-1.369-.49l-1.297-2.247a1.125 1.125 0 01.26-1.431l1.004-.827c.292-.24.437-.613.43-.991a6.932 6.932 0 010-.255c.007-.38-.138-.751-.43-.992l-1.004-.827a1.125 1.125 0 01-.26-1.43l1.297-2.247a1.125 1.125 0 011.37-.491l1.216.456c.356.133.751.072 1.076-.124.072-.044.146-.086.22-.128.332-.183.582-.495.644-.869l.214-1.28z"/><circle cx="12" cy="12" r="3"/>',
  },
]

const navigate = (name: string) => {
  router.push({ name })
}
</script>

<template>
  <div class="flex h-screen overflow-hidden bg-surface-page text-txt-primary" :class="{ 'sidebar-collapsed': isCollapsed }">
    <!-- 左侧导航栏 -->
    <aside class="w-56 bg-surface-sidebar flex flex-col shrink-0 sidebar-transition">
      <!-- 标题区域 -->
      <div class="px-4 py-5">
        <h1 class="text-base font-bold text-txt-sidebarActive tracking-wide leading-tight sidebar-title-full">MVDownload</h1>
        <p class="text-[11px] text-txt-sidebarMuted mt-0.5 sidebar-subtitle-full">电影磁力链接下载工具</p>
      </div>

      <!-- 导航菜单 -->
      <nav class="flex-1 px-2.5 space-y-0.5">
        <button
          v-for="item in navItems"
          :key="item.name"
          @click="navigate(item.name)"
          class="nav-item w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-[13px] text-left transition-all cursor-pointer"
          :class="[
            route.name === item.name
              ? 'active font-medium text-txt-sidebarActive bg-surface-sidebarActive/15'
              : 'text-txt-sidebar hover:text-txt-sidebarActive hover:bg-surface-sidebarHover/40'
          ]"
        >
          <div class="nav-item-inner flex items-center gap-2.5">
            <svg class="w-[18px] h-[18px] shrink-0" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24" v-html="item.icon"></svg>
            <span class="nav-label">{{ item.label }}</span>
          </div>
        </button>
      </nav>

      <!-- 折叠按钮 -->
      <div class="px-3 pb-3">
        <button
          @click="toggleSidebar"
          class="toggle-btn w-full flex items-center justify-center gap-2 py-2 rounded-lg text-txt-sidebarMuted hover:text-txt-sidebarActive hover:bg-surface-sidebarHover/40 transition-all cursor-pointer"
        >
          <svg class="w-4 h-4 transition-transform" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24">
            <path d="M15.75 19.5L8.25 12l7.5-7.5" />
          </svg>
        </button>
      </div>
    </aside>

    <!-- 主内容区 -->
    <main class="flex-1 overflow-auto bg-surface-page">
      <router-view v-slot="{ Component }">
        <Transition name="page-fade" mode="out-in">
          <component :is="Component" />
        </Transition>
      </router-view>
    </main>
  </div>
</template>

<style scoped>
/* 侧边栏过渡 */
.sidebar-transition {
  transition: width 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

/* 导航标签过渡 */
.nav-label {
  transition: opacity 0.2s ease, max-width 0.25s ease;
  white-space: nowrap;
}

/* 导航项激活态指示条 */
.nav-item {
  position: relative;
}
.nav-item.active::before {
  content: '';
  position: absolute;
  left: -12px;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 20px;
  background: #f0eeea;
  border-radius: 0 2px 2px 0;
}

/* ===== 折叠状态 ===== */
.sidebar-collapsed aside {
  width: 64px !important;
}
.sidebar-collapsed .nav-label {
  opacity: 0;
  max-width: 0;
  overflow: hidden;
}
.sidebar-collapsed aside nav button {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}
.sidebar-collapsed .nav-item-inner {
  justify-content: center;
}
.sidebar-collapsed .toggle-btn {
  transform: rotate(180deg);
}
.sidebar-collapsed .nav-item.active::before {
  left: 0;
}

/* 标题折叠占位 */
.sidebar-title-full {
  transition: font-size 0.2s ease;
}
.sidebar-subtitle-full {
  transition: opacity 0.2s ease, max-width 0.25s ease;
  white-space: nowrap;
}
.sidebar-collapsed .sidebar-title-full {
  font-size: 0;
  text-align: center;
}
.sidebar-collapsed .sidebar-title-full::after {
  content: 'MVD';
  font-size: 14px;
}
.sidebar-collapsed .sidebar-subtitle-full {
  font-size: 0;
  text-align: center;
}
.sidebar-collapsed .sidebar-subtitle-full::after {
  content: '下载';
  font-size: 10px;
}
</style>
