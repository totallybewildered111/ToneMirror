<template>
  <div class="text-diff">
    <div class="diff-panels">
      <div class="diff-panel">
        <div class="panel-header">
          <span class="panel-label">原文</span>
        </div>
        <div class="panel-content">
          <template v-for="(seg, idx) in computedSegments" :key="'o-' + idx">
            <span v-if="seg.type === 'delete'" class="diff-del">{{ seg.text }}</span>
            <span v-else-if="seg.type === 'equal'" class="diff-equal">{{ seg.text }}</span>
          </template>
        </div>
      </div>
      <div class="diff-panel">
        <div class="panel-header">
          <span class="panel-label">改写后</span>
        </div>
        <div class="panel-content">
          <template v-for="(seg, idx) in computedSegments" :key="'r-' + idx">
            <span v-if="seg.type === 'insert'" class="diff-ins">{{ seg.text }}</span>
            <span v-else-if="seg.type === 'equal'" class="diff-equal">{{ seg.text }}</span>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import * as diffLib from 'diff'
import type { DiffSegment } from '../types/analysis'

const props = defineProps<{
  original: string
  rewritten: string
  segments: DiffSegment[]
}>()

const computedSegments = computed<DiffSegment[]>(() => {
  if (props.segments && props.segments.length > 0) {
    return props.segments
  }

  // Client-side character-level diff for Chinese text
  const changes = diffLib.diffChars(props.original, props.rewritten)
  return changes.map((change) => ({
    type: change.added ? 'insert' as const : change.removed ? 'delete' as const : 'equal' as const,
    text: change.value,
  }))
})
</script>

<style scoped>
.text-diff {
  width: 100%;
}

.diff-panels {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

@media (max-width: 640px) {
  .diff-panels {
    grid-template-columns: 1fr;
  }
}

.diff-panel {
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  overflow: hidden;
}

.panel-header {
  background: var(--color-bg);
  padding: 8px 14px;
  border-bottom: 1px solid var(--color-border);
}

.panel-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--color-text-secondary);
}

.panel-content {
  padding: 14px;
  font-size: 0.95rem;
  line-height: 1.8;
  min-height: 80px;
  word-break: break-all;
}

.diff-del {
  background: #fef2f2;
  color: #dc2626;
  text-decoration: line-through;
  border-radius: 2px;
  padding: 0 1px;
}

.diff-ins {
  background: #ecfdf5;
  color: #059669;
  border-radius: 2px;
  padding: 0 1px;
  font-weight: 500;
}

.diff-equal {
  color: var(--color-text);
}
</style>
