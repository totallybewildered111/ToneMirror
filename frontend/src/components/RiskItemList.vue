<template>
  <div class="risk-item-list">
    <div v-for="(item, idx) in riskItems" :key="idx" class="risk-card card">
      <div class="risk-card-header">
        <span class="risk-type-badge" :class="'type-' + severityLevel(item.severity)">
          {{ getRiskTypeLabel(item.type) }}
        </span>
        <span class="severity-dots">
          <span
            v-for="d in 5"
            :key="d"
            class="dot"
            :class="{ 'dot-active': d <= item.severity, ['dot-' + severityLevel(item.severity)]: d <= item.severity }"
          ></span>
        </span>
      </div>
      <div class="risk-span-text">
        "{{ item.span }}"
      </div>
      <div class="risk-explanation">
        {{ item.explanation }}
      </div>
      <div v-if="item.possible_effect" class="risk-effect">
        <span class="label">可能影响：</span>{{ item.possible_effect }}
      </div>
      <div v-if="item.recommended_tools?.length" class="risk-tools">
        <span class="label">建议工具：</span>
        <el-tag
          v-for="tool in item.recommended_tools"
          :key="tool"
          size="small"
          class="tool-tag"
        >
          {{ tool }}
        </el-tag>
      </div>
    </div>
    <div v-if="!riskItems || riskItems.length === 0" class="empty-state text-secondary">
      未检测到风险项
    </div>
  </div>
</template>

<script setup lang="ts">
import type { RiskItem } from '../types/analysis'
import { riskTypeLabels } from '../types/analysis'

defineProps<{
  riskItems: RiskItem[]
}>()

function getRiskTypeLabel(type: string): string {
  return riskTypeLabels[type] || type
}

function severityLevel(severity: number): string {
  if (severity <= 1) return 'low'
  if (severity <= 2) return 'moderate'
  if (severity <= 3) return 'high'
  return 'critical'
}
</script>

<style scoped>
.risk-item-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.risk-card {
  padding: 18px;
}

.risk-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.risk-type-badge {
  font-size: 0.8rem;
  font-weight: 600;
  padding: 3px 12px;
  border-radius: 12px;
}

.type-low { background: #ecfdf5; color: var(--color-risk-low); }
.type-moderate { background: #fffbeb; color: var(--color-risk-moderate); }
.type-high { background: #fff7ed; color: var(--color-risk-high); }
.type-critical { background: #fef2f2; color: var(--color-risk-critical); }

.severity-dots {
  display: flex;
  gap: 4px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--color-border);
  transition: background 0.2s;
}

.dot-low { background: var(--color-risk-low); }
.dot-moderate { background: var(--color-risk-moderate); }
.dot-high { background: var(--color-risk-high); }
.dot-critical { background: var(--color-risk-critical); }

.risk-span-text {
  font-size: 0.95rem;
  color: var(--color-text);
  padding: 8px 12px;
  background: var(--color-bg);
  border-radius: 4px;
  margin-bottom: 10px;
  border-left: 3px solid var(--color-border);
  font-style: italic;
}

.risk-explanation {
  font-size: 0.9rem;
  color: var(--color-text);
  line-height: 1.6;
  margin-bottom: 8px;
}

.risk-effect {
  font-size: 0.85rem;
  color: var(--color-text-secondary);
  margin-bottom: 8px;
}

.risk-tools {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.label {
  font-size: 0.8rem;
  color: var(--color-text-secondary);
  font-weight: 500;
}

.tool-tag {
  font-size: 0.75rem;
}

.empty-state {
  text-align: center;
  padding: 24px;
}
</style>
