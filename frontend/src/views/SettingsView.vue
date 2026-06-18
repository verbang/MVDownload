<script setup lang="ts">
import { ref, onMounted } from 'vue'

interface Setting {
  key: string
  value: string | null
  is_secret: boolean
  updated_at: string
  value_preview?: string
}

const settings = ref<Setting[]>([])
const loading = ref(false)
const saving = ref(false)
const message = ref('')

// 表单数据
const form = ref({
  tmdb_access_token: '',
  '115_cookie': '',
  btdigg_timeout_seconds: '15',
  search_cache_ttl_seconds: '600',
  download_refresh_interval_seconds: '20',
})

// 获取设置
const fetchSettings = async () => {
  loading.value = true
  try {
    const response = await fetch('/api/settings')
    if (response.ok) {
      settings.value = await response.json()
      // 填充表单（敏感字段不回填）
      settings.value.forEach(s => {
        if (!s.is_secret && s.value) {
          (form.value as any)[s.key] = s.value
        }
      })
    }
  } catch (error) {
    message.value = '获取设置失败'
  } finally {
    loading.value = false
  }
}

// 保存设置
const saveSettings = async () => {
  saving.value = true
  message.value = ''

  try {
    // 只发送非空值
    const payload: Record<string, string> = {}
    if (form.value.tmdb_access_token) {
      payload.tmdb_access_token = form.value.tmdb_access_token
    }
    if (form.value['115_cookie']) {
      payload['115_cookie'] = form.value['115_cookie']
    }
    payload.btdigg_timeout_seconds = form.value.btdigg_timeout_seconds
    payload.search_cache_ttl_seconds = form.value.search_cache_ttl_seconds
    payload.download_refresh_interval_seconds = form.value.download_refresh_interval_seconds

    const response = await fetch('/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })

    if (response.ok) {
      message.value = '设置已保存'
      await fetchSettings()
    } else {
      message.value = '保存失败'
    }
  } catch (error) {
    message.value = '保存失败'
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  fetchSettings()
})
</script>

<template>
  <div class="page-wrap">
    <h2 class="text-xl font-bold text-txt-primary mb-5">设置</h2>

    <div class="soft-card p-6">
      <div v-if="loading" class="text-center py-8 text-txt-muted">加载中...</div>

      <form v-else @submit.prevent="saveSettings" class="space-y-5">
        <!-- TMDB Token -->
        <div>
          <label class="block text-[13px] font-medium text-txt-secondary mb-1.5">
            TMDB Access Token
          </label>
          <input
            v-model="form.tmdb_access_token"
            type="password"
            placeholder="输入新的 Token（留空保持不变）"
            class="soft-input"
          />
          <p v-if="settings.find(s => s.key === 'tmdb_access_token')" class="text-[11px] text-txt-faint mt-1">
            当前值：{{ settings.find(s => s.key === 'tmdb_access_token')?.value_preview || '未设置' }}
          </p>
        </div>

        <!-- 115 Cookie -->
        <div>
          <label class="block text-[13px] font-medium text-txt-secondary mb-1.5">
            115 Cookie
          </label>
          <textarea
            v-model="form['115_cookie']"
            rows="3"
            placeholder="输入新的 Cookie（留空保持不变）"
            class="soft-input resize-none"
          ></textarea>
          <p v-if="settings.find(s => s.key === '115_cookie')" class="text-[11px] text-txt-faint mt-1">
            当前值：{{ settings.find(s => s.key === '115_cookie')?.value_preview || '未设置' }}
          </p>
        </div>

        <!-- BTDigg 超时 -->
        <div>
          <label class="block text-[13px] font-medium text-txt-secondary mb-1.5">
            BTDigg 请求超时（秒）
          </label>
          <input
            v-model="form.btdigg_timeout_seconds"
            type="number"
            class="soft-input font-mono"
          />
        </div>

        <!-- 搜索缓存时间 -->
        <div>
          <label class="block text-[13px] font-medium text-txt-secondary mb-1.5">
            搜索缓存时间（秒）
          </label>
          <input
            v-model="form.search_cache_ttl_seconds"
            type="number"
            class="soft-input font-mono"
          />
        </div>

        <!-- 任务刷新间隔 -->
        <div>
          <label class="block text-[13px] font-medium text-txt-secondary mb-1.5">
            下载任务刷新间隔（秒）
          </label>
          <input
            v-model="form.download_refresh_interval_seconds"
            type="number"
            class="soft-input font-mono"
          />
        </div>

        <!-- 提交按钮 -->
        <div class="flex items-center gap-3 pt-2">
          <button
            type="submit"
            :disabled="saving"
            class="soft-button-primary px-6 py-2.5 text-sm"
          >
            {{ saving ? '保存中...' : '保存设置' }}
          </button>

          <span v-if="message" :class="message.includes('失败') ? 'text-red-600' : 'text-emerald-600'" class="text-[13px]">
            {{ message.includes('失败') ? message : '✓ ' + message }}
          </span>
        </div>
      </form>
    </div>
  </div>
</template>
