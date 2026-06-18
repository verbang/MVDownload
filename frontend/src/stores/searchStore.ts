import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { MovieCandidate, SearchResult, ProviderInfo } from '../types/api'
import { identifyMovie } from '../api/movies'
import { createSearch, getProviders } from '../api/searches'

export const useSearchStore = defineStore('search', () => {
  // 状态
  const loading = ref(false)
  const error = ref<string | null>(null)
  const step = ref<'input' | 'identifying' | 'searching' | 'results'>('input')
  const candidates = ref<MovieCandidate[]>([])
  const selectedCandidate = ref<MovieCandidate | null>(null)
  const searchResult = ref<SearchResult | null>(null)

  // 资源站选择
  const providers = ref<ProviderInfo[]>([])
  const selectedProviderKeys = ref<string[]>([])

  // 计算属性
  const primaryResources = computed(() => searchResult.value?.resources.primary ?? [])
  const possibleResources = computed(() => searchResult.value?.resources.possible ?? [])

  // 加载资源站列表
  async function loadProviders() {
    try {
      providers.value = await getProviders()
      // 默认全选
      selectedProviderKeys.value = providers.value.map(p => p.key)
    } catch {
      providers.value = []
    }
  }

  // 切换资源站选择
  function toggleProvider(key: string) {
    const idx = selectedProviderKeys.value.indexOf(key)
    if (idx >= 0) {
      selectedProviderKeys.value.splice(idx, 1)
    } else {
      selectedProviderKeys.value.push(key)
    }
  }

  // 识别影片
  async function identify(title: string, year?: number) {
    loading.value = true
    error.value = null
    candidates.value = []
    selectedCandidate.value = null
    searchResult.value = null

    try {
      const result = await identifyMovie(title, year)
      candidates.value = result.candidates
      step.value = 'identifying'
    } catch (e: any) {
      error.value = e.message || '识别影片失败'
    } finally {
      loading.value = false
    }
  }

  // 选择候选并搜索
  async function selectCandidateAndSearch(candidate: MovieCandidate) {
    selectedCandidate.value = candidate
    loading.value = true
    error.value = null
    step.value = 'searching'

    try {
      const keys = selectedProviderKeys.value.length > 0
        ? selectedProviderKeys.value
        : undefined
      const result = await createSearch(
        candidate.title,
        candidate.year ?? undefined,
        candidate.tmdb_id,
        keys
      )
      searchResult.value = result
      step.value = 'results'
    } catch (e: any) {
      error.value = e.message || '搜索失败'
      step.value = 'identifying'
    } finally {
      loading.value = false
    }
  }

  // 重置
  function reset() {
    loading.value = false
    error.value = null
    step.value = 'input'
    candidates.value = []
    selectedCandidate.value = null
    searchResult.value = null
  }

  return {
    loading,
    error,
    step,
    candidates,
    selectedCandidate,
    searchResult,
    primaryResources,
    possibleResources,
    providers,
    selectedProviderKeys,
    loadProviders,
    toggleProvider,
    identify,
    selectCandidateAndSearch,
    reset,
  }
})
