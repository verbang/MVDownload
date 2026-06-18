<script setup lang="ts">
// 搜索页 - 完整实现
import { ref, watch, onMounted } from 'vue'
import { useSearchStore } from '../stores/searchStore'
import type { MovieCandidate, Resource } from '../types/api'
import MovieCandidateCard from '../components/MovieCandidateCard.vue'
import ResourceCard from '../components/ResourceCard.vue'

const store = useSearchStore()

// 输入框绑定
const queryTitle = ref('')
const queryYear = ref<number | undefined>(undefined)

// 可能相关区域是否展开
const showPossible = ref(false)

// 资源站选择展开
const showProviders = ref(false)

// 页面加载时获取资源站列表
onMounted(() => {
  store.loadProviders()
})

// 发起搜索
function handleSearch() {
  if (!queryTitle.value.trim()) return
  store.identify(queryTitle.value.trim(), queryYear.value || undefined)
}

// 键盘事件：回车搜索
function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter') {
    handleSearch()
  }
}

// 选择候选影片
function handleSelectCandidate(candidate: MovieCandidate) {
  store.selectCandidateAndSearch(candidate)
}

// 下载资源
async function handleDownload(resource: Resource) {
  try {
    const response = await fetch('/api/downloads', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        magnet_uri: resource.magnet_uri,
        title: resource.title,
        info_hash: resource.info_hash,
      }),
    })
    if (response.ok) {
      alert('下载任务已提交: ' + resource.title)
    } else {
      const err = await response.json().catch(() => ({}))
      alert('提交下载失败: ' + (err.error?.message || '未知错误'))
    }
  } catch {
    alert('提交下载失败，请检查网络连接')
  }
}

// 关闭错误提示
function clearError() {
  store.error = null
}

// 重置搜索
function handleReset() {
  store.reset()
  queryTitle.value = ''
  queryYear.value = undefined
  showPossible.value = false
}

// 监听 step 变化，重置可能相关区域展开状态
watch(() => store.step, () => {
  showPossible.value = false
})
</script>

<template>
  <div class="page-wrap">
    <h2 class="text-xl font-bold text-txt-primary mb-5">搜索资源</h2>

    <!-- 错误提示条 -->
    <div
      v-if="store.error"
      class="soft-alert mb-4 bg-red-50 border-red-200 text-red-700 flex items-center justify-between"
    >
      <span>{{ store.error }}</span>
      <button
        class="text-red-400 hover:text-red-600 transition-colors ml-4"
        @click="clearError"
      >
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
        </svg>
      </button>
    </div>

    <!-- 搜索输入区 -->
    <div class="mb-8">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div class="flex-1 flex items-center bg-surface-card border border-line rounded-xl overflow-hidden shadow-[0_1px_0_rgba(44,43,40,0.03)] focus-within:border-txt-muted transition-colors">
          <div class="pl-4">
            <svg class="w-4 h-4 text-txt-faint" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24">
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
            </svg>
          </div>
          <input
            v-model="queryTitle"
            type="text"
            placeholder="输入电影名称"
            class="flex-1 px-3 py-3 text-sm text-txt-primary placeholder-txt-faint outline-none bg-transparent"
            @keydown="handleKeydown"
          />
          <div class="pr-2">
            <input
              v-model.number="queryYear"
              type="number"
              placeholder="年份"
              class="w-16 px-2 py-1.5 text-sm text-txt-secondary placeholder-txt-faint outline-none bg-surface-page rounded-lg text-center font-mono border-0"
              @keydown="handleKeydown"
            />
          </div>
        </div>
        <button
          :disabled="store.loading || !queryTitle.trim()"
          class="soft-button-primary px-5 py-3 text-sm"
          @click="handleSearch"
        >
          <span v-if="store.loading && store.step === 'input'">识别中...</span>
          <span v-else>搜索</span>
        </button>
        <button
          v-if="store.step !== 'input'"
          class="soft-button-secondary px-4 py-3 text-sm"
          @click="handleReset"
        >
          重置
        </button>
      </div>

      <!-- 资源站选择 -->
      <div v-if="store.providers.length > 0" class="mt-3">
        <button
          class="text-sm text-txt-faint hover:text-txt-secondary flex items-center gap-1"
          @click="showProviders = !showProviders"
        >
          <svg class="w-4 h-4 transition-transform" :class="{ 'rotate-90': showProviders }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
          </svg>
          资源站选择 ({{ store.selectedProviderKeys.length }}/{{ store.providers.length }})
        </button>
        <div v-if="showProviders" class="mt-2 flex flex-wrap gap-2">
          <label
            v-for="p in store.providers"
            :key="p.key"
            class="inline-flex items-center gap-1.5 px-3 py-1.5 border rounded-lg cursor-pointer transition-colors text-sm shadow-[0_1px_0_rgba(44,43,40,0.03)]"
            :class="store.selectedProviderKeys.includes(p.key)
              ? 'border-btn-dark bg-surface-page text-txt-primary'
              : 'border-line-light bg-surface-card text-txt-secondary hover:border-line'"
            @click="store.toggleProvider(p.key)"
          >
            <input
              type="checkbox"
              :checked="store.selectedProviderKeys.includes(p.key)"
              class="rounded border-line text-btn-dark focus:ring-btn-dark"
              @click.stop
              @change="store.toggleProvider(p.key)"
            />
            <span class="font-medium">{{ p.name }}</span>
            <span class="text-xs text-txt-faint">{{ p.desc }}</span>
          </label>
        </div>
      </div>
    </div>

    <!-- 识别中状态 -->
    <div
      v-if="store.loading && store.step === 'input'"
      class="soft-card p-8 mb-6"
    >
      <div class="flex items-center justify-center gap-3 py-4 text-txt-muted">
        <div class="spinner"></div>
        <span>正在识别影片...</span>
      </div>
    </div>

    <!-- 候选区 -->
    <div v-if="store.step === 'identifying' || (store.step === 'searching' && store.candidates.length)" class="mb-6">
      <h3 class="text-sm font-medium text-txt-primary mb-3">选择影片</h3>

      <!-- 搜索中状态覆盖在候选列表上方 -->
      <div
        v-if="store.loading && store.step === 'searching'"
        class="soft-card-compact text-txt-secondary px-4 py-3 mb-4 flex items-center gap-3 text-sm"
      >
        <div class="spinner" style="width:16px;height:16px;border-width:1.5px"></div>
        正在搜索资源...
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        <MovieCandidateCard
          v-for="candidate in store.candidates"
          :key="candidate.tmdb_id"
          :candidate="candidate"
          :selected="store.selectedCandidate?.tmdb_id === candidate.tmdb_id"
          @select="handleSelectCandidate"
        />
      </div>
    </div>

    <!-- 结果区 -->
    <div v-if="store.step === 'results' && store.searchResult" class="space-y-6">
      <!-- 影片信息头 -->
      <div class="soft-card p-5">
        <div class="flex items-center justify-between">
          <div>
            <h3 class="text-base font-bold text-txt-primary">
              {{ store.searchResult.movie.title }}
              <span
                v-if="store.searchResult.movie.localized_title"
                class="text-sm font-normal text-txt-muted ml-2"
              >
                {{ store.searchResult.movie.localized_title }}
              </span>
            </h3>
            <p v-if="store.searchResult.movie.year" class="text-sm text-txt-muted mt-0.5">
              {{ store.searchResult.movie.year }} 年
            </p>
            <div v-if="store.searchResult.keywords.length" class="flex flex-wrap gap-1.5 mt-2">
              <span
                v-for="(keyword, i) in store.searchResult.keywords"
                :key="i"
                class="px-2 py-0.5 bg-surface-page text-txt-muted text-[11px] rounded-md font-mono border border-line-light"
              >
                {{ keyword }}
              </span>
            </div>
          </div>
          <span class="text-sm text-txt-faint font-mono">
            {{ store.searchResult.session_id.slice(0, 8) }}...
          </span>
        </div>
      </div>

      <!-- 主列表 -->
      <div>
        <h3 class="text-sm font-medium text-txt-primary mb-3">
          主列表
          <span class="text-txt-faint font-normal ml-1">
            {{ store.primaryResources.length }}
          </span>
        </h3>
        <div v-if="store.primaryResources.length" class="space-y-2">
          <ResourceCard
            v-for="resource in store.primaryResources"
            :key="resource.info_hash"
            :resource="resource"
            @download="handleDownload"
          />
        </div>
        <div v-else class="soft-card-compact p-6 text-center text-txt-muted">
          暂无主要匹配资源
        </div>
      </div>

      <!-- 可能相关 -->
      <div v-if="store.possibleResources.length">
        <button
          class="flex items-center gap-2 text-sm text-txt-faint hover:text-txt-secondary transition-colors btn-press"
          @click="showPossible = !showPossible"
        >
          <svg
            class="w-3 h-3 transition-transform"
            :class="{ 'rotate-90': showPossible }"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
          </svg>
          可能相关
          <span class="text-[11px] text-txt-faint font-mono">
            {{ store.possibleResources.length }}
          </span>
        </button>
        <div v-if="showPossible" class="mt-3 space-y-2">
          <ResourceCard
            v-for="resource in store.possibleResources"
            :key="resource.info_hash"
            :resource="resource"
            @download="handleDownload"
          />
        </div>
      </div>
    </div>

    <!-- 空状态 -->
    <div
      v-if="store.step === 'input' && !store.loading"
      class="soft-card p-8"
    >
      <p class="text-txt-muted text-sm text-center">输入电影名称和年份开始搜索</p>
    </div>
  </div>
</template>
