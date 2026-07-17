<template>
  <div class="emotion-panel card">
    <h3 class="section-title">情绪分析</h3>
    <div class="emotion-content">
      <div class="emotion-tags">
        <div class="emotion-tag-group">
          <span class="tag-label">主要情绪</span>
          <span class="emotion-tag primary" :class="'emotion-' + (emotionCssMap[emotion.primary] || emotion.primary)">
            {{ getEmotionLabel(emotion.primary) }}
          </span>
        </div>
        <div v-if="emotion.secondary" class="emotion-tag-group">
          <span class="tag-label">次要情绪</span>
          <span class="emotion-tag secondary" :class="'emotion-' + (emotionCssMap[emotion.secondary] || emotion.secondary)">
            {{ getEmotionLabel(emotion.secondary) }}
          </span>
        </div>
      </div>
      <div class="emotion-detail">
        <div class="detail-row">
          <span class="detail-label">情绪强度</span>
          <div class="intensity-bar-wrapper">
            <div class="intensity-bar">
              <div
                class="intensity-fill"
                :style="{ width: (emotion.intensity / 5 * 100) + '%' }"
                :class="intensityClass"
              ></div>
            </div>
            <span class="intensity-value">{{ emotion.intensity }} / 5</span>
          </div>
        </div>
        <div class="detail-row">
          <span class="detail-label">语气特征</span>
          <span class="tone-tag" :class="'tone-' + (toneCssMap[emotion.tone] || emotion.tone)">
            {{ getToneLabel(emotion.tone) }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { EmotionResult } from '../types/analysis'
import { emotionLabels, toneLabels } from '../types/analysis'

const props = defineProps<{
  emotion: EmotionResult
}>()

function getEmotionLabel(key: string): string {
  return emotionLabels[key] || key
}

function getToneLabel(key: string): string {
  return toneLabels[key] || key
}

const emotionCssMap: Record<string, string> = {
  '愤怒': 'anger', '厌恶': 'disgust', '悲伤': 'sadness', '恐惧': 'fear',
  '惊讶': 'surprise', '喜悦': 'joy', '轻蔑': 'contempt', '焦虑': 'anxiety',
  '中性': 'neutral', '不满': 'disgust', '失望': 'sadness', '委屈': 'anxiety',
  '担忧': 'anxiety',
}

const toneCssMap: Record<string, string> = {
  '对抗性': 'confrontational', '指责性': 'confrontational', '批评性': 'confrontational',
  '猜疑性': 'defensive', '陈述性': 'neutral', '攻击性': 'aggressive',
  '讽刺性': 'sarcastic', '被动攻击': 'passive_aggressive', '和解性': 'conciliatory',
}

const intensityClass = computed(() => {
  if (props.emotion.intensity <= 2) return 'intensity-low'
  if (props.emotion.intensity <= 3) return 'intensity-medium'
  return 'intensity-high'
})
</script>

<style scoped>
.emotion-panel {
  padding: 24px;
}

.emotion-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.emotion-tags {
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
}

.emotion-tag-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.tag-label {
  font-size: 0.75rem;
  color: var(--color-text-secondary);
}

.emotion-tag {
  display: inline-block;
  padding: 6px 18px;
  border-radius: 20px;
  font-weight: 600;
  font-size: 0.95rem;
}

.emotion-tag.primary {
  font-size: 1rem;
}

.emotion-anger { background: #fef2f2; color: #dc2626; }
.emotion-disgust { background: #fef3c7; color: #b45309; }
.emotion-sadness { background: #eff6ff; color: #2563eb; }
.emotion-fear { background: #f5f3ff; color: #7c3aed; }
.emotion-surprise { background: #ecfdf5; color: #059669; }
.emotion-joy { background: #fefce8; color: #ca8a04; }
.emotion-contempt { background: #fdf2f8; color: #db2777; }
.emotion-anxiety { background: #fff7ed; color: #ea580c; }
.emotion-neutral { background: #f1f5f9; color: #475569; }

.emotion-detail {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.detail-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.detail-label {
  font-size: 0.85rem;
  color: var(--color-text-secondary);
  min-width: 70px;
}

.intensity-bar-wrapper {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
}

.intensity-bar {
  flex: 1;
  max-width: 200px;
  height: 8px;
  background: var(--color-border);
  border-radius: 4px;
  overflow: hidden;
}

.intensity-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.4s ease;
}

.intensity-low { background: var(--color-success); }
.intensity-medium { background: var(--color-warning); }
.intensity-high { background: var(--color-danger); }

.intensity-value {
  font-size: 0.8rem;
  color: var(--color-text-secondary);
  font-weight: 500;
}

.tone-tag {
  padding: 3px 12px;
  border-radius: 12px;
  font-size: 0.85rem;
  font-weight: 500;
  background: #f1f5f9;
  color: var(--color-text);
}

.tone-confrontational { background: #fef2f2; color: #dc2626; }
.tone-aggressive { background: #fff7ed; color: #ea580c; }
.tone-sarcastic { background: #fdf2f8; color: #db2777; }
.tone-defensive { background: #fefce8; color: #ca8a04; }
.tone-neutral { background: #f1f5f9; color: #475569; }
.tone-passive_aggressive { background: #f5f3ff; color: #7c3aed; }
.tone-conciliatory { background: #ecfdf5; color: #059669; }
</style>
