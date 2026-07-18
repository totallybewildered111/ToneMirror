<template>
  <div class="capability-panel card">
    <h2 class="section-title">模型能力</h2>
    <p class="form-hint">
      模型能力可由系统推测，但不同服务商的兼容实现可能存在差异。
    </p>
    <div class="capability-grid">
      <div class="cap-item" v-for="cap in capabilities" :key="cap.key">
        <el-tag :type="cap.value ? 'success' : 'info'" size="small">
          {{ cap.value ? '支持' : '不支持' }}
        </el-tag>
        <span class="cap-label">{{ cap.label }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  capabilities: Array<{ key: string; label: string; value: boolean }>
}>()
</script>

<style scoped>
.capability-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 8px;
  margin-top: 8px;
}

.cap-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.85rem;
}

.cap-label {
  color: var(--color-text-secondary);
}

.form-hint {
  font-size: 0.78rem;
  color: var(--color-text-secondary);
  margin-bottom: 8px;
}
</style>
