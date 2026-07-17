<template>
  <div class="text-input-panel">
    <div class="textarea-wrapper">
      <el-input
        type="textarea"
        :model-value="modelValue"
        :placeholder="placeholder"
        :maxlength="maxLength"
        :autosize="{ minRows: 6, maxRows: 14 }"
        resize="vertical"
        @update:model-value="$emit('update:modelValue', $event)"
      />
      <div class="char-count" :class="{ 'char-warn': charRatio > 0.9, 'char-over': charRatio >= 1 }">
        {{ modelValue.length }} / {{ maxLength }}
      </div>
    </div>
    <div v-if="modelValue.length > 0 && modelValue.length < 2" class="input-hint">
      请至少输入 2 个字符
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  modelValue: string
  maxLength?: number
}>(), {
  maxLength: 3000,
})

defineEmits<{
  'update:modelValue': [value: string]
}>()

const placeholder = '输入你准备发送、发布或提交的文本……'

const charRatio = computed(() => props.modelValue.length / props.maxLength)
</script>

<style scoped>
.text-input-panel {
  width: 100%;
}

.textarea-wrapper {
  position: relative;
}

.textarea-wrapper :deep(.el-textarea__inner) {
  font-size: 1rem;
  line-height: 1.8;
  padding: 16px;
  border-radius: var(--radius);
  border-color: var(--color-border);
  box-shadow: none;
  transition: border-color 0.2s;
}

.textarea-wrapper :deep(.el-textarea__inner:focus) {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.08);
}

.char-count {
  text-align: right;
  font-size: 0.8rem;
  color: var(--color-text-secondary);
  margin-top: 6px;
}

.char-warn {
  color: var(--color-warning);
}

.char-over {
  color: var(--color-danger);
}

.input-hint {
  margin-top: 8px;
  font-size: 0.8rem;
  color: var(--color-warning);
}
</style>
