<template>
  <div class="status-panel card">
    <h2 class="section-title">运行状态</h2>

    <div v-if="store.settings" class="status-grid">
      <div class="status-item">
        <span class="status-label">配置模式</span>
        <span class="status-value">{{ modeLabels[store.settings.configured_mode] || store.settings.configured_mode }}</span>
      </div>
      <div class="status-item">
        <span class="status-label">实际模式</span>
        <span class="status-value" :class="modeClass">
          {{ activeModeLabels[store.settings.active_mode] || store.settings.active_mode }}
        </span>
      </div>
      <div class="status-item">
        <span class="status-label">API Key</span>
        <el-tag :type="store.settings.api_key_configured ? 'success' : 'info'" size="small">
          {{ store.settings.api_key_configured ? '已配置' : '未配置' }}
        </el-tag>
      </div>
      <div class="status-item">
        <span class="status-label">当前模型</span>
        <span class="status-value mono">{{ store.settings.model || 'N/A' }}</span>
      </div>
      <div class="status-item">
        <span class="status-label">API 风格</span>
        <span class="status-value">{{ apiStyleLabels[store.settings.api_style] }}</span>
      </div>
      <div class="status-item">
        <span class="status-label">配置来源</span>
        <span class="status-value">{{ configSourceLabels[store.settings.config_source] }}</span>
      </div>
    </div>

    <div v-if="store.settings?.warnings.length" class="status-warnings">
      <el-alert
        v-for="(w, i) in store.settings.warnings"
        :key="i"
        :title="w"
        type="warning"
        :closable="false"
        show-icon
        style="margin-bottom: 8px"
      />
    </div>

    <div v-if="store.settings?.restart_required" class="restart-notice">
      <el-alert title="部分配置需要重启后端才能生效" type="info" :closable="false" show-icon />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useLLMSettingsStore } from '../../stores/llmSettings'
import {
  modeLabels,
  activeModeLabels,
  apiStyleLabels,
  configSourceLabels,
} from '../../types/llmSettings'

const store = useLLMSettingsStore()

const modeClass = computed(() => {
  const mode = store.settings?.active_mode
  if (mode === 'fallback') return 'mode-warning'
  if (mode === 'mock') return 'mode-info'
  return 'mode-success'
})
</script>

<style scoped>
.status-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
}

.status-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.status-label {
  font-size: 0.8rem;
  color: var(--color-text-secondary);
}

.status-value {
  font-size: 0.9rem;
  font-weight: 500;
}

.status-value.mono {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.85rem;
}

.mode-warning { color: #e6a23c; }
.mode-info { color: #409eff; }
.mode-success { color: #67c23a; }
</style>
