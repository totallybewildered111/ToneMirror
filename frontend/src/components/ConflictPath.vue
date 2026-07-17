<template>
  <div class="conflict-path card">
    <h3 class="section-title">冲突升级路径</h3>
    <div class="path-flow">
      <template v-for="(step, idx) in path" :key="idx">
        <div class="path-node" :class="{ 'node-first': idx === 0, 'node-last': idx === path.length - 1 }">
          <div class="node-number">{{ idx + 1 }}</div>
          <div class="node-text">{{ step }}</div>
        </div>
        <div v-if="idx < path.length - 1" class="path-arrow">
          <svg width="24" height="16" viewBox="0 0 24 16" fill="none">
            <path d="M2 8H20M20 8L14 2M20 8L14 14" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
      </template>
    </div>
    <div v-if="!path || path.length === 0" class="empty-state text-secondary">
      未检测到冲突升级路径
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  path: string[]
}>()
</script>

<style scoped>
.conflict-path {
  padding: 24px;
}

.path-flow {
  display: flex;
  align-items: stretch;
  gap: 4px;
  overflow-x: auto;
  padding: 8px 0;
}

.path-node {
  flex: 1;
  min-width: 120px;
  max-width: 200px;
  background: var(--color-bg);
  border-radius: var(--radius);
  padding: 14px;
  position: relative;
  border: 1px solid var(--color-border);
  transition: border-color 0.2s;
}

.node-first {
  border-color: var(--color-success);
}

.node-last {
  border-color: var(--color-danger);
}

.node-number {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--color-primary);
  color: white;
  font-size: 0.75rem;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 8px;
}

.node-text {
  font-size: 0.85rem;
  line-height: 1.5;
  color: var(--color-text);
}

.path-arrow {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  padding: 0 2px;
}

.empty-state {
  text-align: center;
  padding: 24px;
}

@media (max-width: 640px) {
  .path-flow {
    flex-direction: column;
    align-items: stretch;
  }

  .path-node {
    max-width: none;
  }

  .path-arrow {
    justify-content: center;
    transform: rotate(90deg);
    padding: 4px 0;
  }
}
</style>
