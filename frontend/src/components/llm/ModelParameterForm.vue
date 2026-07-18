<template>
  <div class="param-form card">
    <h2 class="section-title">模型参数</h2>

    <el-form label-position="top" class="settings-form">
      <el-form-item label="请求超时 (秒)">
        <el-slider v-model="store.formTimeout" :min="5" :max="300" :step="5" show-input />
      </el-form-item>

      <el-form-item label="最大重试次数">
        <el-slider v-model="store.formMaxRetries" :min="0" :max="5" :step="1" show-input />
      </el-form-item>

      <el-form-item label="温度 (Temperature)">
        <el-slider v-model="store.formTemperature" :min="0" :max="2" :step="0.1" show-input />
        <div class="form-hint">值越高输出越随机，值越低输出越确定。推荐 0.2。</div>
      </el-form-item>

      <el-form-item label="最大输出 Token">
        <el-slider v-model="store.formMaxTokens" :min="256" :max="32768" :step="256" show-input />
      </el-form-item>

      <el-divider />

      <el-form-item>
        <div class="toggle-group">
          <el-form-item label="并行改写" class="toggle-item">
            <el-switch v-model="store.formRewriteParallel" />
          </el-form-item>
          <el-form-item label="一致性审核" class="toggle-item">
            <el-switch v-model="store.formConsistencyReview" />
          </el-form-item>
          <el-form-item label="JSON 修复" class="toggle-item">
            <el-switch v-model="store.formJsonRepair" />
          </el-form-item>
          <el-form-item label="失败降级" class="toggle-item">
            <el-switch v-model="store.formFallback" />
          </el-form-item>
        </div>
      </el-form-item>

      <el-form-item v-if="store.formFallback" label="降级模式">
        <el-select v-model="store.formFallbackMode" style="width: 200px">
          <el-option value="mock" label="Mock" />
          <el-option value="rules" label="Rules" />
        </el-select>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { useLLMSettingsStore } from '../../stores/llmSettings'

const store = useLLMSettingsStore()
</script>

<style scoped>
.toggle-group {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 12px;
  width: 100%;
}

.toggle-item {
  margin-bottom: 0 !important;
}

.toggle-item :deep(.el-form-item__label) {
  font-size: 0.85rem;
}

.form-hint {
  font-size: 0.78rem;
  color: var(--color-text-secondary);
  margin-top: 4px;
}
</style>
