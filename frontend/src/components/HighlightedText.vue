<template>
  <div class="highlighted-text">
    <div class="text-display" ref="textContainer">
      <template v-for="(segment, idx) in segments" :key="idx">
        <span
          v-if="segment.risk"
          class="risk-span"
          :class="'severity-' + severityLevel(segment.risk.severity)"
          :ref="(el) => setSpanRef(el as HTMLElement, idx)"
          @mouseenter="showPopover(idx)"
          @mouseleave="hidePopover(idx)"
        >
          {{ segment.text }}
          <div v-if="activePopover === idx" class="risk-popover" @mouseenter="keepPopover(idx)" @mouseleave="hidePopover(idx)">
            <div class="popover-header">
              <span class="popover-type">{{ getRiskTypeLabel(segment.risk.type) }}</span>
              <span class="popover-severity" :class="'sev-' + severityLevel(segment.risk.severity)">
                {{ severityLabel(segment.risk.severity) }}
              </span>
            </div>
            <div class="popover-explanation">{{ segment.risk.explanation }}</div>
            <div v-if="segment.risk.possible_effect" class="popover-effect">
              <span class="effect-label">可能影响：</span>{{ segment.risk.possible_effect }}
            </div>
            <div v-if="segment.risk.recommended_tools?.length" class="popover-tools">
              <el-tag
                v-for="tool in segment.risk.recommended_tools"
                :key="tool"
                size="small"
                type="info"
                class="tool-tag"
              >
                {{ tool }}
              </el-tag>
            </div>
          </div>
        </span>
        <span v-else>{{ segment.text }}</span>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import type { RiskItem } from '../types/analysis'
import { riskTypeLabels } from '../types/analysis'

interface TextSegment {
  text: string
  risk: RiskItem | null
}

const props = defineProps<{
  text: string
  riskItems: RiskItem[]
}>()

const activePopover = ref<number | null>(null)
let popoverTimer: ReturnType<typeof setTimeout> | null = null

function setSpanRef(_el: HTMLElement, _idx: number) {
  // ref tracking if needed
}

function showPopover(idx: number) {
  if (popoverTimer) {
    clearTimeout(popoverTimer)
    popoverTimer = null
  }
  activePopover.value = idx
}

function keepPopover(_idx: number) {
  if (popoverTimer) {
    clearTimeout(popoverTimer)
    popoverTimer = null
  }
}

function hidePopover(idx: number) {
  popoverTimer = setTimeout(() => {
    if (activePopover.value === idx) {
      activePopover.value = null
    }
  }, 200)
}

function getRiskTypeLabel(type: string): string {
  return riskTypeLabels[type] || type
}

function severityLevel(severity: number): string {
  if (severity <= 1) return 'low'
  if (severity <= 2) return 'moderate'
  if (severity <= 3) return 'high'
  return 'critical'
}

function severityLabel(severity: number): string {
  const labels: Record<number, string> = {
    1: '轻微',
    2: '较低',
    3: '中等',
    4: '严重',
    5: '极严重',
  }
  return labels[severity] || `${severity}`
}

const segments = computed<TextSegment[]>(() => {
  if (!props.riskItems || props.riskItems.length === 0) {
    return [{ text: props.text, risk: null }]
  }

  const sorted = [...props.riskItems].sort((a, b) => a.start - b.start)
  const result: TextSegment[] = []
  let cursor = 0

  for (const item of sorted) {
    const start = Math.max(item.start, cursor)
    if (start > cursor) {
      result.push({ text: props.text.slice(cursor, start), risk: null })
    }
    const end = Math.min(item.end, props.text.length)
    if (end > start) {
      result.push({ text: props.text.slice(start, end), risk: item })
    }
    cursor = Math.max(cursor, end)
  }

  if (cursor < props.text.length) {
    result.push({ text: props.text.slice(cursor), risk: null })
  }

  return result
})
</script>

<style scoped>
.highlighted-text {
  width: 100%;
}

.text-display {
  font-size: 1.05rem;
  line-height: 2;
  padding: 20px;
  background: var(--color-bg);
  border-radius: var(--radius);
  position: relative;
  word-break: break-all;
}

.risk-span {
  position: relative;
  cursor: pointer;
  border-radius: 3px;
  padding: 1px 2px;
  transition: background-color 0.2s;
}

.severity-low {
  background: rgba(16, 185, 129, 0.12);
  border-bottom: 2px solid var(--color-risk-low);
}

.severity-moderate {
  background: rgba(245, 158, 11, 0.12);
  border-bottom: 2px solid var(--color-risk-moderate);
}

.severity-high {
  background: rgba(249, 115, 22, 0.15);
  border-bottom: 2px solid var(--color-risk-high);
}

.severity-critical {
  background: rgba(239, 68, 68, 0.15);
  border-bottom: 2px solid var(--color-risk-critical);
}

.risk-span:hover {
  filter: brightness(0.95);
}

.risk-popover {
  position: absolute;
  bottom: calc(100% + 8px);
  left: 0;
  min-width: 280px;
  max-width: 380px;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  box-shadow: 0 4px 12px rgba(0,0,0,0.12);
  padding: 14px;
  z-index: 1000;
  font-size: 0.85rem;
  line-height: 1.5;
}

.popover-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.popover-type {
  font-weight: 600;
  color: var(--color-text);
}

.popover-severity {
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 12px;
  font-weight: 500;
}

.sev-low { background: #ecfdf5; color: var(--color-risk-low); }
.sev-moderate { background: #fffbeb; color: var(--color-risk-moderate); }
.sev-high { background: #fff7ed; color: var(--color-risk-high); }
.sev-critical { background: #fef2f2; color: var(--color-risk-critical); }

.popover-explanation {
  color: var(--color-text);
  margin-bottom: 8px;
}

.popover-effect {
  color: var(--color-text-secondary);
  font-size: 0.8rem;
  margin-bottom: 8px;
}

.effect-label {
  font-weight: 500;
}

.popover-tools {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.tool-tag {
  font-size: 0.75rem;
}
</style>
