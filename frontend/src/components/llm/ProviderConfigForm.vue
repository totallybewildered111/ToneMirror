<template>
  <div class="provider-form card">
    <h2 class="section-title">提供商与连接配置</h2>

    <el-form label-position="top" class="settings-form">
      <el-form-item label="运行模式">
        <el-select v-model="store.formMode" style="width: 100%">
          <el-option value="mock" label="演示模式 (mock)" />
          <el-option value="llm" label="真实模型 (llm)" />
          <el-option value="hybrid" label="混合分析 (hybrid)" />
        </el-select>
      </el-form-item>

      <el-form-item label="提供商预设">
        <el-select v-model="store.formProvider" style="width: 100%" @change="onProviderChange">
          <el-option
            v-for="(preset, key) in store.presets"
            :key="key"
            :value="key"
            :label="preset.label"
          />
        </el-select>
        <div class="form-hint">预设仅用于快速填充，最终应以服务商当前官方文档为准。</div>
      </el-form-item>

      <el-form-item label="API Base URL">
        <el-input
          v-model="store.formBaseUrl"
          placeholder="https://api.openai.com/v1"
          clearable
        />
      </el-form-item>

      <el-form-item label="API Key">
        <SecretInput v-model="store.formApiKey" :configured="store.isConfigured" />
        <div class="form-hint">
          出于安全考虑，已保存的 API Key 不会回显。输入新值后保存可替换当前密钥，留空则保持不变。
        </div>
      </el-form-item>

      <el-form-item label="API 风格">
        <el-select v-model="store.formApiStyle" style="width: 100%">
          <el-option value="chat_completions" label="Chat Completions" />
          <el-option value="responses" label="Responses" />
        </el-select>
      </el-form-item>

      <el-form-item label="模型名称">
        <ModelSelector />
      </el-form-item>
    </el-form>

    <div class="form-actions">
      <el-button type="primary" :loading="store.saving" @click="handleSave">
        保存配置
      </el-button>
    </div>

    <el-alert
      v-if="store.saveResult"
      :title="store.saveResult.message"
      :type="store.saveResult.saved ? 'success' : 'error'"
      :closable="true"
      show-icon
      style="margin-top: 12px"
    />
  </div>
</template>

<script setup lang="ts">
import { useLLMSettingsStore } from '../../stores/llmSettings'
import SecretInput from './SecretInput.vue'
import ModelSelector from './ModelSelector.vue'

const store = useLLMSettingsStore()

function onProviderChange(key: string) {
  store.applyPreset(key)
}

async function handleSave() {
  await store.saveSettings()
}
</script>

<style scoped>
.settings-form :deep(.el-form-item) {
  margin-bottom: 18px;
}

.form-hint {
  font-size: 0.78rem;
  color: var(--color-text-secondary);
  margin-top: 4px;
  line-height: 1.4;
}

.form-actions {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}
</style>
