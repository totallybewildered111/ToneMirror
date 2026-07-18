<template>
  <div class="container llm-settings-page">
    <h1 class="page-title">模型设置</h1>
    <p class="page-subtitle">配置和管理 LLM 模型连接参数。修改后保存即可生效。</p>

    <el-skeleton :loading="store.loading" :rows="8" animated>
      <template #default>
        <div class="settings-sections">
          <LLMStatusPanel />
          <ProviderConfigForm />
          <ModelParameterForm />
          <ConnectionTestPanel />
          <DiagnosticsPanel />
        </div>
      </template>
    </el-skeleton>

    <ResetSettingsDialog v-model="showResetDialog" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useLLMSettingsStore } from '../stores/llmSettings'
import LLMStatusPanel from '../components/llm/LLMStatusPanel.vue'
import ProviderConfigForm from '../components/llm/ProviderConfigForm.vue'
import ModelParameterForm from '../components/llm/ModelParameterForm.vue'
import ConnectionTestPanel from '../components/llm/ConnectionTestPanel.vue'
import DiagnosticsPanel from '../components/llm/DiagnosticsPanel.vue'
import ResetSettingsDialog from '../components/llm/ResetSettingsDialog.vue'

const store = useLLMSettingsStore()
const showResetDialog = ref(false)

onMounted(async () => {
  await Promise.all([store.fetchSettings(), store.fetchPresets()])
})
</script>

<style scoped>
.llm-settings-page {
  max-width: 800px;
}

.page-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: 4px;
}

.page-subtitle {
  font-size: 0.9rem;
  color: var(--color-text-secondary);
  margin-bottom: 28px;
}

.settings-sections {
  display: flex;
  flex-direction: column;
  gap: 24px;
}
</style>
