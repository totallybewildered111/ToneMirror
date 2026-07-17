<template>
  <div class="audience-reactions">
    <h3 class="section-title">受众可能反应</h3>
    <div class="reactions-grid">
      <div v-for="(reaction, idx) in reactions" :key="idx" class="reaction-card card">
        <div class="reaction-header">
          <span class="audience-type">{{ reaction.audience }}</span>
          <span class="likelihood-badge" :class="'like-' + reaction.likelihood">
            {{ likelihoodLabel(reaction.likelihood) }}
          </span>
        </div>
        <div class="reaction-text">
          {{ reaction.reaction }}
        </div>
      </div>
    </div>
    <div v-if="!reactions || reactions.length === 0" class="empty-state text-secondary">
      暂无受众反应预测
    </div>
  </div>
</template>

<script setup lang="ts">
import type { AudienceReaction } from '../types/analysis'
import { audienceLabels } from '../types/analysis'

defineProps<{
  reactions: AudienceReaction[]
}>()

function getAudienceLabel(key: string): string {
  return audienceLabels[key as keyof typeof audienceLabels] || key
}

function likelihoodLabel(level: string): string {
  const labels: Record<string, string> = {
    high: '高概率',
    medium: '中概率',
    low: '低概率',
  }
  return labels[level] || level
}
</script>

<style scoped>
.audience-reactions {
  width: 100%;
}

.reactions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}

.reaction-card {
  padding: 16px;
}

.reaction-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.audience-type {
  font-weight: 600;
  font-size: 0.9rem;
  color: var(--color-text);
}

.likelihood-badge {
  font-size: 0.75rem;
  padding: 2px 10px;
  border-radius: 12px;
  font-weight: 500;
}

.like-high {
  background: #fef2f2;
  color: var(--color-danger);
}

.like-medium {
  background: #fffbeb;
  color: #b45309;
}

.like-low {
  background: #ecfdf5;
  color: var(--color-success);
}

.reaction-text {
  font-size: 0.9rem;
  line-height: 1.6;
  color: var(--color-text);
}

.empty-state {
  text-align: center;
  padding: 24px;
}
</style>
