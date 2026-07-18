<template>
  <div class="risk-summary card">
    <div class="summary-header">
      <div class="risk-badge" :class="'badge-' + analysisResult.risk_level">
        <span class="badge-icon">{{ riskIcon }}</span>
        <span class="badge-label">{{ riskLabel }}</span>
      </div>
      <el-tooltip :content="sourceModeTooltip" placement="top">
        <span class="source-mode-badge" :class="'source-mode-' + analysisResult.source_mode">
          {{ sourceModeLabel }}
        </span>
      </el-tooltip>
      <div class="score-group">
        <div class="score-item">
          <span class="score-value" :class="'text-risk-' + analysisResult.risk_level">
            {{ analysisResult.execution.duration_ms }}ms
          </span>
          <span class="score-label">分析耗时</span>
        </div>
        <div class="score-divider"></div>
        <div class="score-item">
          <span class="score-value score-confidence">
            {{ reliabilityLabel }}
          </span>
          <span class="score-label">分析可靠性</span>
        </div>
      </div>
    </div>
    <div class="summary-text">
      {{ analysisResult.summary }}
    </div>
    <div class="summary-meta">
      <el-tag size="small" type="info">核心意图：{{ analysisResult.core_intent }}</el-tag>
      <el-tag size="small" type="info">用户立场：{{ analysisResult.user_position }}</el-tag>
      <el-tag size="small" type="info">言语行为：{{ analysisResult.speech_act.primary_type }}</el-tag>
      <el-tag size="small" type="info">使用/提及：{{ analysisResult.mention_use.mode }}</el-tag>
    </div>
    <div class="dimension-grid">
      <div class="dimension"><b>人际语用</b><span>{{ score(analysisResult.pragmatic_analysis.score) }}</span><small>{{ analysisResult.pragmatic_analysis.summary }}</small></div>
      <div class="dimension"><b>内容安全</b><span>{{ score(analysisResult.harmful_content_analysis.score) }}</span><small>{{ analysisResult.harmful_content_analysis.summary }}</small></div>
      <div class="dimension"><b>事实核验</b><span>{{ factStatus }}</span><small>{{ analysisResult.factuality_analysis.summary }}</small></div>
      <div class="dimension"><b>公开传播</b><span>{{ analysisResult.distribution_analysis.public_post_risk }}</span><small>{{ analysisResult.distribution_analysis.summary }}</small></div>
    </div>
    <el-alert
      v-if="analysisResult.source_mode === 'mock'"
      title="演示数据：以下结果用于界面展示，不代表真实文本分析。"
      type="warning" :closable="false" show-icon class="mode-alert"
    />
    <el-alert
      v-if="analysisResult.execution.configured_mode !== 'mock' && !analysisResult.execution.llm_calls.analysis"
      title="该结果未经过真实模型分析。"
      type="error" :closable="false" show-icon class="mode-alert"
    />
    <div v-if="analysisResult.warnings && analysisResult.warnings.length" class="analysis-warnings">
      <el-alert
        v-for="(warning, idx) in analysisResult.warnings"
        :key="idx"
        :title="warning"
        type="warning"
        :closable="false"
        show-icon
        style="margin-bottom: 6px"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { AnalysisResult } from '../types/analysis'
import { sourceModeLabels, sourceModeDescriptions } from '../types/analysis'

const props = defineProps<{
  analysisResult: AnalysisResult
}>()

const sourceModeLabel = computed(() => {
  if (props.analysisResult.execution.configured_mode !== 'mock' && !props.analysisResult.execution.llm_calls.analysis) {
    return props.analysisResult.execution.fallback_used ? '本地规则降级' : '无有效模型分析'
  }
  return sourceModeLabels[props.analysisResult.source_mode] || props.analysisResult.source_mode
})

const sourceModeTooltip = computed(() => {
  return sourceModeDescriptions[props.analysisResult.source_mode] || ''
})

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

const reliabilityLabel = computed(() => ({ high: '高', medium: '中', low: '低', demo: '演示', unknown: '未知' }[props.analysisResult.analysis_reliability.level] || '未知'))
const factStatus = computed(() => props.analysisResult.factuality_analysis.fact_check_required
  ? (props.analysisResult.factuality_analysis.fact_check.status === 'unavailable' ? '未启用' : props.analysisResult.factuality_analysis.fact_check.status)
  : '不适用')
const score = (value: number | null) => value === null ? '不适用' : value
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

.source-mode-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 12px;
  border-radius: 16px;
  font-size: 0.75rem;
  font-weight: 600;
  cursor: default;
}

.source-mode-mock {
  background: #eff6ff;
  color: #2563eb;
}

.source-mode-llm {
  background: #ecfdf5;
  color: #059669;
}

.source-mode-hybrid {
  background: #f5f3ff;
  color: #7c3aed;
}

.source-mode-fallback {
  background: #fff7ed;
  color: #d97706;
}

.analysis-warnings {
  margin-top: 16px;
}

.dimension-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 18px; }
.dimension { display: flex; flex-direction: column; gap: 6px; padding: 14px; border: 1px solid var(--color-border); border-radius: 8px; }
.dimension span { font-size: 1.35rem; font-weight: 700; color: var(--color-primary); }
.dimension small { color: var(--color-text-secondary); line-height: 1.45; }
.mode-alert { margin-top: 14px; }
@media (max-width: 768px) { .dimension-grid { grid-template-columns: 1fr 1fr; } }
</style>
