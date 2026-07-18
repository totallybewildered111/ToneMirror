<template>
  <el-dialog
    :model-value="modelValue"
    title="恢复默认配置"
    width="420px"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <p>确定要恢复所有 LLM 配置为默认值吗？</p>
    <p class="warning-text">此操作将清除当前保存的 API Key 和所有自定义配置。</p>

    <template #footer>
      <el-button @click="$emit('update:modelValue', false)">取消</el-button>
      <el-button type="danger" :loading="store.saving" @click="handleReset">
        确认恢复
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { useLLMSettingsStore } from '../../stores/llmSettings'
import { ElMessage } from 'element-plus'

defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()

const store = useLLMSettingsStore()

async function handleReset() {
  const ok = await store.doResetSettings()
  if (ok) {
    ElMessage.success('配置已恢复为默认值')
  }
  emit('update:modelValue', false)
}
</script>

<style scoped>
.warning-text {
  color: #e6a23c;
  font-size: 0.85rem;
  margin-top: 8px;
}
</style>
