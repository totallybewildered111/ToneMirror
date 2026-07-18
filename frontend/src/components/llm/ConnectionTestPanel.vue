<template>
  <div class="test-panel card">
    <h2 class="section-title">连接测试</h2>

    <div class="test-actions">
      <el-button
        type="primary"
        :loading="store.testing"
        :disabled="!canTest"
        @click="handleTest"
      >
        {{ store.testing ? '测试中...' : '测试连接' }}
      </el-button>
    </div>

    <div v-if="store.testResult" class="test-result">
      <el-alert
        :title="store.testResult.message"
        :type="store.testResult.success ? 'success' : 'error'"
        :closable="false"
        show-icon
      >
        <template #default>
          <div class="result-details">
            <span v-if="store.testResult.latency_ms">耗时: {{ store.testResult.latency_ms }}ms</span>
            <span v-if="store.testResult.http_status">状态码: {{ store.testResult.http_status }}</span>
            <span v-if="store.testResult.model">模型: {{ store.testResult.model }}</span>
          </div>
          <div v-if="store.testResult.suggestions.length" class="result-suggestions">
            <p class="suggestions-label">建议:</p>
            <ul>
              <li v-for="(s, i) in store.testResult.suggestions" :key="i">{{ s }}</li>
            </ul>
          </div>
        </template>
      </el-alert>
    </div>

    <div class="test-stages">
      <p class="form-hint">测试将按阶段进行：校验配置 → 连接服务 → 验证身份 → 调用模型</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useLLMSettingsStore } from '../../stores/llmSettings'

const store = useLLMSettingsStore()

const canTest = computed(() => {
  return store.formBaseUrl && store.formModel
})

async function handleTest() {
  await store.doTestConnection()
}
</script>

<style scoped>
.test-actions {
  margin-bottom: 12px;
}

.result-details {
  display: flex;
  gap: 16px;
  font-size: 0.85rem;
  margin-top: 8px;
}

.result-suggestions {
  margin-top: 8px;
  font-size: 0.85rem;
}

.suggestions-label {
  font-weight: 500;
  margin-bottom: 4px;
}

.result-suggestions ul {
  margin: 0;
  padding-left: 20px;
}

.test-stages {
  margin-top: 12px;
}

.form-hint {
  font-size: 0.78rem;
  color: var(--color-text-secondary);
}
</style>
