/** Pinia store for LLM settings management */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type {
  LLMSettingsPublic,
  LLMSettingsUpdate,
  SaveResult,
  ConnectionTestResult,
  ModelInfo,
  ModelListResult,
  LLMCallDiagnostic,
  DiagnosticStats,
  ProviderPreset,
} from '../types/llmSettings'
import * as api from '../api/llmSettings'

export const useLLMSettingsStore = defineStore('llmSettings', () => {
  // State
  const settings = ref<LLMSettingsPublic | null>(null)
  const loading = ref(false)
  const saving = ref(false)
  const testing = ref(false)
  const listingModels = ref(false)
  const error = ref<string | null>(null)

  const saveResult = ref<SaveResult | null>(null)
  const testResult = ref<ConnectionTestResult | null>(null)
  const modelList = ref<ModelInfo[]>([])
  const modelListMessage = ref('')
  const diagnostics = ref<LLMCallDiagnostic[]>([])
  const stats = ref<DiagnosticStats | null>(null)
  const presets = ref<Record<string, ProviderPreset>>({})

  // Form state (editable copy, not saved yet)
  const formMode = ref<'mock' | 'llm' | 'hybrid'>('mock')
  const formProvider = ref('custom')
  const formBaseUrl = ref('')
  const formApiKey = ref('')
  const formModel = ref('')
  const formApiStyle = ref<'chat_completions' | 'responses'>('chat_completions')
  const formTimeout = ref(60)
  const formMaxRetries = ref(2)
  const formTemperature = ref(0.2)
  const formMaxTokens = ref(4000)
  const formRewriteParallel = ref(true)
  const formConsistencyReview = ref(true)
  const formJsonRepair = ref(true)
  const formFallback = ref(true)
  const formFallbackMode = ref('mock')

  // Admin token (in-memory only, never persisted)
  const adminToken = ref('')

  // Getters
  const isConfigured = computed(() => settings.value?.api_key_configured ?? false)
  const activeMode = computed(() => settings.value?.active_mode ?? 'mock')
  const hasWarnings = computed(() => (settings.value?.warnings.length ?? 0) > 0)

  // Actions
  function populateFormFromSettings(s: LLMSettingsPublic) {
    formMode.value = s.configured_mode
    formProvider.value = s.provider
    formBaseUrl.value = s.base_url
    formModel.value = s.model
    formApiStyle.value = s.api_style
    formTimeout.value = s.timeout_seconds
    formMaxRetries.value = s.max_retries
    formTemperature.value = s.temperature
    formMaxTokens.value = s.max_output_tokens
    formRewriteParallel.value = s.rewrite_parallel
    formConsistencyReview.value = s.consistency_review_enabled
    formJsonRepair.value = s.json_repair_enabled
    formFallback.value = s.fallback_enabled
    formFallbackMode.value = s.fallback_mode
    // Do NOT populate formApiKey — security
    formApiKey.value = ''
  }

  async function fetchSettings() {
    loading.value = true
    error.value = null
    try {
      settings.value = await api.getSettings()
      populateFormFromSettings(settings.value)
    } catch (e: unknown) {
      const err = e as { response?: { data?: { error?: { message?: string } } }; message?: string }
      error.value = err?.response?.data?.error?.message || err?.message || '获取配置失败'
    } finally {
      loading.value = false
    }
  }

  async function fetchPresets() {
    try {
      presets.value = await api.getPresets()
    } catch {
      // Non-fatal
    }
  }

  async function saveSettings(): Promise<boolean> {
    saving.value = true
    error.value = null
    saveResult.value = null
    try {
      const update: LLMSettingsUpdate = {
        mode: formMode.value,
        provider: formProvider.value,
        base_url: formBaseUrl.value,
        model: formModel.value,
        api_style: formApiStyle.value,
        timeout_seconds: formTimeout.value,
        max_retries: formMaxRetries.value,
        temperature: formTemperature.value,
        max_output_tokens: formMaxTokens.value,
        rewrite_parallel: formRewriteParallel.value,
        consistency_review_enabled: formConsistencyReview.value,
        json_repair_enabled: formJsonRepair.value,
        fallback_enabled: formFallback.value,
        fallback_mode: formFallbackMode.value,
      }
      if (formApiKey.value) {
        update.api_key = formApiKey.value
      }
      const result = await api.updateSettings(update)
      saveResult.value = result
      // Clear API key input after save
      formApiKey.value = ''
      // Refresh public settings
      await fetchSettings()
      return result.saved
    } catch (e: unknown) {
      const err = e as { response?: { data?: { error?: { message?: string }; detail?: string } }; message?: string }
      error.value = err?.response?.data?.error?.message || err?.response?.data?.detail || err?.message || '保存失败'
      return false
    } finally {
      saving.value = false
    }
  }

  async function doTestConnection(): Promise<boolean> {
    testing.value = true
    error.value = null
    testResult.value = null
    try {
      const result = await api.testConnection({
        provider: formProvider.value,
        base_url: formBaseUrl.value,
        api_key: formApiKey.value || undefined,
        model: formModel.value,
        api_style: formApiStyle.value,
        timeout_seconds: Math.min(formTimeout.value, 60),
      })
      testResult.value = result
      return result.success
    } catch (e: unknown) {
      const err = e as { response?: { data?: { error?: { message?: string } } }; message?: string }
      error.value = err?.response?.data?.error?.message || err?.message || '连接测试失败'
      return false
    } finally {
      testing.value = false
    }
  }

  async function fetchModels(): Promise<void> {
    listingModels.value = true
    modelList.value = []
    modelListMessage.value = ''
    try {
      const result = await api.listModels({
        base_url: formBaseUrl.value,
        api_key: formApiKey.value || undefined,
        provider: formProvider.value,
      })
      modelList.value = result.models
      modelListMessage.value = result.message
    } catch (e: unknown) {
      const err = e as { response?: { data?: { error?: { message?: string } } }; message?: string }
      modelListMessage.value = err?.response?.data?.error?.message || err?.message || '获取模型列表失败'
    } finally {
      listingModels.value = false
    }
  }

  async function doClearApiKey(): Promise<boolean> {
    try {
      await api.clearApiKey()
      await fetchSettings()
      return true
    } catch {
      error.value = '清除 API Key 失败'
      return false
    }
  }

  async function fetchDiagnostics() {
    try {
      diagnostics.value = await api.getDiagnostics()
    } catch {
      // Non-fatal
    }
  }

  async function fetchStats() {
    try {
      stats.value = await api.getStats()
    } catch {
      // Non-fatal
    }
  }

  async function doClearDiagnostics() {
    try {
      await api.clearDiagnostics()
      diagnostics.value = []
    } catch {
      // Non-fatal
    }
  }

  async function doResetSettings(): Promise<boolean> {
    saving.value = true
    try {
      const result = await api.resetSettings()
      saveResult.value = result
      await fetchSettings()
      return result.saved
    } catch {
      error.value = '恢复默认配置失败'
      return false
    } finally {
      saving.value = false
    }
  }

  function applyPreset(providerKey: string) {
    const preset = presets.value[providerKey]
    if (!preset) return
    formProvider.value = providerKey
    if (preset.base_url) {
      formBaseUrl.value = preset.base_url
    }
    formApiStyle.value = preset.api_style as 'chat_completions' | 'responses'
  }

  return {
    // State
    settings, loading, saving, testing, listingModels, error,
    saveResult, testResult, modelList, modelListMessage,
    diagnostics, stats, presets,
    // Form
    formMode, formProvider, formBaseUrl, formApiKey, formModel,
    formApiStyle, formTimeout, formMaxRetries, formTemperature, formMaxTokens,
    formRewriteParallel, formConsistencyReview, formJsonRepair,
    formFallback, formFallbackMode,
    // Admin
    adminToken,
    // Getters
    isConfigured, activeMode, hasWarnings,
    // Actions
    fetchSettings, fetchPresets, saveSettings, doTestConnection,
    fetchModels, doClearApiKey, fetchDiagnostics, fetchStats,
    doClearDiagnostics, doResetSettings, applyPreset,
  }
})
