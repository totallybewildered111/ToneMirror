<template>
  <div class="model-selector">
    <div class="selector-row">
      <el-input
        v-model="store.formModel"
        placeholder="输入模型名称，如 gpt-4o"
        clearable
        style="flex: 1"
      />
      <el-button :loading="store.listingModels" @click="handleFetchModels" size="small">
        获取列表
      </el-button>
    </div>

    <div v-if="modelFilter" class="model-filter">
      <el-input
        v-model="modelFilter"
        placeholder="搜索模型..."
        size="small"
        clearable
        style="margin-top: 8px"
      />
    </div>

    <div v-if="filteredModels.length" class="model-list">
      <div
        v-for="m in filteredModels"
        :key="m.id"
        class="model-item"
        :class="{ active: m.id === store.formModel }"
        @click="selectModel(m.id)"
      >
        <span class="model-id">{{ m.id }}</span>
        <span v-if="m.owned_by" class="model-owner">{{ m.owned_by }}</span>
      </div>
    </div>

    <div v-if="store.modelListMessage && !store.listingModels" class="model-message">
      {{ store.modelListMessage }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useLLMSettingsStore } from '../../stores/llmSettings'

const store = useLLMSettingsStore()
const modelFilter = ref('')

const filteredModels = computed(() => {
  if (!modelFilter.value) return store.modelList
  const q = modelFilter.value.toLowerCase()
  return store.modelList.filter(m => m.id.toLowerCase().includes(q))
})

function selectModel(id: string) {
  store.formModel = id
}

async function handleFetchModels() {
  if (!store.formBaseUrl) return
  await store.fetchModels()
  if (store.modelList.length > 5) {
    modelFilter.value = ''
  }
}
</script>

<style scoped>
.selector-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.model-list {
  margin-top: 8px;
  max-height: 200px;
  overflow-y: auto;
  border: 1px solid var(--color-border);
  border-radius: 6px;
}

.model-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 12px;
  cursor: pointer;
  font-size: 0.85rem;
  transition: background 0.15s;
}

.model-item:hover {
  background: var(--color-bg);
}

.model-item.active {
  background: #eff6ff;
  color: var(--color-primary);
}

.model-id {
  font-family: 'JetBrains Mono', monospace;
}

.model-owner {
  font-size: 0.75rem;
  color: var(--color-text-secondary);
}

.model-message {
  font-size: 0.8rem;
  color: var(--color-text-secondary);
  margin-top: 8px;
}
</style>
