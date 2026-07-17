<template>
  <div class="risk-summary card">
    <div class="summary-header">
      <div class="risk-badge" :class="'badge-' + analysisResult.risk_level">
        <span class="badge-icon">{{ riskIcon }}</span>
        <span class="badge-label">{{ riskLabel }}</span>
      </div>
      <div class="score-group">
        <div class="score-item">
          <span class="score-value" :class="'text-risk-' + analysisResult.risk_level">
            {{ analysisResult.risk_score }}
          </span>
          <span class="score-label">风险评分</span>
        </div>
        <div class="score-divider"></div>
        <div class="score-item">
          <span class="score-value score-confidence">
            {{ Math.round(analysisResult.confidence * 100) }}%
          </span>
          <span class="score-label">置信度</span>
        </div>
      </div>
    </div>
    <div class="summary-text">
      {{ analysisResult.summary }}
    </div>
    <div class="summary-meta">
      <el-tag size="small" type="info">核心意图：{{ analysisResult.core_intent }}</el-tag>
      <el-tag size="small" type="info">用户立场：{{ analysisResult.user_position }}</el-tag>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { AnalysisResult } from '../types/analysis'

const props = defineProps<{
  analysisResult: AnalysisResult
}>()

const riskIcon = computed(() => {
  const icons: Record<string, string> = {
    low: '\u2713',
    moderate: '\u26A0',
    high: '\u26A0',
    critical: '\u2716',
  }
  return icons[props.analysisResult.risk_level] || '\u26A0'
})

const riskLabel = computed(() => {
  const labels: Record<string, string> = {
    low: '低风险',
    moderate: '中风险',
    high: '高风险',
    critical: '极高风险',
  }
  return labels[props.analysisResult.risk_level] || '未知'
})
</script>

<style scoped>
.risk-summary {
  padding: 28px;
}

.summary-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 20px;
}

.risk-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 20px;
  border-radius: 24px;
  font-weight: 600;
  font-size: 1rem;
}

.badge-low {
  background: #ecfdf5;
  color: var(--color-risk-low);
}

.badge-moderate {
  background: #fffbeb;
  color: var(--color-risk-moderate);
}

.badge-high {
  background: #fff7ed;
  color: var(--color-risk-high);
}

.badge-critical {
  background: #fef2f2;
  color: var(--color-risk-critical);
}

.badge-icon {
  font-size: 1.1rem;
}

.score-group {
  display: flex;
  align-items: center;
  gap: 20px;
}

.score-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.score-value {
  font-size: 1.75rem;
  font-weight: 700;
  line-height: 1.2;
}

.score-label {
  font-size: 0.75rem;
  color: var(--color-text-secondary);
  margin-top: 2px;
}

.score-divider {
  width: 1px;
  height: 36px;
  background: var(--color-border);
}

.text-risk-low { color: var(--color-risk-low); }
.text-risk-moderate { color: var(--color-risk-moderate); }
.text-risk-high { color: var(--color-risk-high); }
.text-risk-critical { color: var(--color-risk-critical); }

.score-confidence {
  color: var(--color-primary);
}

.summary-text {
  font-size: 0.95rem;
  line-height: 1.7;
  color: var(--color-text);
  margin-bottom: 16px;
  padding: 16px;
  background: var(--color-bg);
  border-radius: 6px;
}

.summary-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
