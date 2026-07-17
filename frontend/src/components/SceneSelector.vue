<template>
  <div class="scene-selector">
    <el-select
      :model-value="modelValue"
      placeholder="选择场景"
      @update:model-value="$emit('update:modelValue', $event)"
      style="width: 100%"
    >
      <el-option
        v-for="(label, key) in sceneLabels"
        :key="key"
        :label="label"
        :value="key"
      />
    </el-select>
  </div>
</template>

<script setup lang="ts">
import { sceneLabels } from '../types/analysis'
import type { Scene } from '../types/analysis'

defineProps<{
  modelValue: Scene
}>()

defineEmits<{
  'update:modelValue': [value: Scene]
}>()
</script>
