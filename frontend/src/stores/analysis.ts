import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type {
  Scene,
  Audience,
  Relationship,
  AnalysisResult,
  RewriteResult,
  CompareResult,
} from '../types/analysis'
import { analyzeText, rewriteText, compareText } from '../api/client'

export const useAnalysisStore = defineStore('analysis', () => {
  // State
  const inputText = ref('')
  const scene = ref<Scene>('general')
  const audience = ref<Audience>('unknown')
  const relationship = ref<Relationship>('unknown')
  const preserveEmotion = ref(true)
  const preserveStyle = ref(true)

  const analysisResult = ref<AnalysisResult | null>(null)
  const rewriteResults = ref<RewriteResult[]>([])
  const compareResult = ref<CompareResult | null>(null)

  const loading = ref(false)
  const error = ref<string | null>(null)

  // Getters
  const riskLevel = computed(() => analysisResult.value?.risk_level ?? null)

  const riskScore = computed(() => analysisResult.value?.risk_score ?? 0)

  const hasResults = computed(() => analysisResult.value !== null)

  // Actions
  function setInput(text: string) {
    inputText.value = text
  }

  function setScene(s: Scene) {
    scene.value = s
  }

  function setAudience(a: Audience) {
    audience.value = a
  }

  function setRelationship(r: Relationship) {
    relationship.value = r
  }

  async function analyze() {
    if (inputText.value.trim().length < 2) {
      error.value = '请输入至少2个字符的文本'
      return false
    }

    loading.value = true
    error.value = null
    rewriteResults.value = []
    compareResult.value = null

    try {
      const result = await analyzeText({
        text: inputText.value,
        scene: scene.value,
        audience: audience.value,
        relationship: relationship.value,
        preserve_emotion: preserveEmotion.value,
        preserve_style: preserveStyle.value,
      })
      analysisResult.value = result

      // Automatically trigger rewrite after analysis
      try {
        const rewriteRes = await rewriteText({
          text: inputText.value,
          analysis_result: result,
          mode: 'balanced',
        })
        rewriteResults.value = rewriteRes.rewrites
      } catch {
        // Rewrite failure is non-fatal
        console.warn('改写请求失败，可稍后手动重试')
      }

      return true
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string }
      error.value = err?.response?.data?.detail || err?.message || '分析失败，请稍后重试'
      return false
    } finally {
      loading.value = false
    }
  }

  async function rewrite() {
    if (!analysisResult.value) return

    loading.value = true
    error.value = null

    try {
      const result = await rewriteText({
        text: inputText.value,
        analysis_result: analysisResult.value,
        mode: 'balanced',
      })
      rewriteResults.value = result.rewrites
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string }
      error.value = err?.response?.data?.detail || err?.message || '改写失败，请稍后重试'
    } finally {
      loading.value = false
    }
  }

  async function compare(original: string, rewritten: string) {
    loading.value = true
    error.value = null

    try {
      const result = await compareText({ original, rewritten })
      compareResult.value = result
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } }; message?: string }
      error.value = err?.response?.data?.detail || err?.message || '对比失败，请稍后重试'
    } finally {
      loading.value = false
    }
  }

  function loadExample(text: string, s: Scene, a: Audience, r: Relationship) {
    inputText.value = text
    scene.value = s
    audience.value = a
    relationship.value = r
  }

  function reset() {
    inputText.value = ''
    scene.value = 'general'
    audience.value = 'unknown'
    relationship.value = 'unknown'
    preserveEmotion.value = true
    preserveStyle.value = true
    analysisResult.value = null
    rewriteResults.value = []
    compareResult.value = null
    loading.value = false
    error.value = null
  }

  return {
    // State
    inputText,
    scene,
    audience,
    relationship,
    preserveEmotion,
    preserveStyle,
    analysisResult,
    rewriteResults,
    compareResult,
    loading,
    error,
    // Getters
    riskLevel,
    riskScore,
    hasResults,
    // Actions
    setInput,
    setScene,
    setAudience,
    setRelationship,
    analyze,
    rewrite,
    compare,
    loadExample,
    reset,
  }
})
