<template>
  <div class="secret-input-wrapper">
    <el-input
      v-model="localValue"
      :type="visible ? 'text' : 'password'"
      placeholder="输入新的 API Key"
      autocomplete="new-password"
      name="tonemirror-new-api-key"
      clearable
    >
      <template #append>
        <el-button @click="visible = !visible" :icon="visible ? 'Hide' : 'View'" size="small">
          {{ visible ? '隐藏' : '显示' }}
        </el-button>
      </template>
    </el-input>
    <div class="secret-status">
      <el-tag v-if="configured" type="success" size="small">当前已配置</el-tag>
      <el-tag v-else-if="localValue" type="warning" size="small">新密钥待保存</el-tag>
      <el-tag v-else type="info" size="small">未配置</el-tag>
      <el-button
        v-if="configured"
        type="danger"
        size="small"
        text
        @click="handleClear"
      >
        清除当前 Key
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessageBox } from 'element-plus'
import { useLLMSettingsStore } from '../../stores/llmSettings'

const props = defineProps<{
  modelValue: string
  configured: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const store = useLLMSettingsStore()
const visible = ref(false)
const localValue = ref(props.modelValue)

watch(() => props.modelValue, (v) => { localValue.value = v })
watch(localValue, (v) => { emit('update:modelValue', v) })

async function handleClear() {
  try {
    await ElMessageBox.confirm(
      '确定要清除已保存的 API Key 吗？清除后 LLM 模式将无法使用。',
      '确认清除',
      { confirmButtonText: '清除', cancelButtonText: '取消', type: 'warning' }
    )
    const ok = await store.doClearApiKey()
    if (ok) {
      localValue.value = ''
    }
  } catch {
    // Cancelled
  }
}
</script>

<style scoped>
.secret-status {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 6px;
}
</style>
