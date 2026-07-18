<template>
  <div class="rewrite-tabs card">
    <h3 class="section-title">改写建议</h3>
    <el-tabs v-model="activeTab" type="border-card">
      <el-tab-pane
        v-for="rw in rewrites"
        :key="rw.mode"
        :label="getModeLabel(rw.mode)"
        :name="rw.mode"
      >
        <div class="rewrite-content">
          <div class="rewritten-text-box">
            <div class="rewritten-text">{{ rw.text }}</div>
          </div>
          <div class="rewrite-actions">
            <el-button
              type="primary"
              size="small"
              :icon="CopyDocument"
              @click="copyText(rw.text)"
            >
              {{ copiedMode === rw.mode ? '已复制' : '复制文本' }}
            </el-button>
            <el-button
              size="small"
              @click="openDiff(rw)"
            >
              查看差异
            </el-button>
          </div>
          <div class="quality-scores">
            <h4 class="quality-title">质量评分</h4>
            <div class="quality-list">
              <div v-for="(value, key) in rw.quality" :key="key" class="quality-row">
                <span class="quality-label">{{ getQualityLabel(key as string) }}</span>
                <div class="quality-bar-wrapper">
                  <div class="quality-bar">
                    <div
                      class="quality-fill"
                      :class="qualityFillClass(key as string, value)"
                      :style="{ width: (value * 100) + '%' }"
                    ></div>
                  </div>
                  <span class="quality-value">{{ Math.round(value * 100) }}%</span>
                </div>
              </div>
            </div>
          </div>
          <div v-if="rw.warnings && rw.warnings.length" class="rewrite-warnings">
            <el-tag
              v-for="(warning, idx) in rw.warnings"
              :key="idx"
              type="warning"
              size="small"
              style="margin-right: 6px; margin-bottom: 4px"
            >
              {{ warning }}
            </el-tag>
          </div>
          <div v-if="rw.changes?.length" class="changes-list">
            <h4 class="quality-title">修改内容</h4>
            <div v-for="(change, idx) in rw.changes" :key="idx" class="change-item">
              <div class="change-original">
                <span class="change-label">原文：</span>
                <span class="change-text-del">{{ change.original }}</span>
              </div>
              <div class="change-rewritten">
                <span class="change-label">改为：</span>
                <span class="change-text-add">{{ change.replacement }}</span>
              </div>
              <div class="change-reason">{{ change.reason }}</div>
            </div>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <el-dialog
      v-model="diffVisible"
      title="文本差异对比"
      width="720px"
      :close-on-click-modal="true"
      top="5vh"
    >
      <TextDiff
        v-if="diffVisible && currentDiff"
        :original="originalText"
        :rewritten="currentDiff.text"
        :segments="[]"
      />
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { CopyDocument } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import type { RewriteResult } from '../types/analysis'
import { rewriteModeLabels, qualityLabels } from '../types/analysis'
import TextDiff from './TextDiff.vue'

const props = defineProps<{
  rewrites: RewriteResult[]
  originalText: string
}>()

const activeTab = ref(props.rewrites?.[0]?.mode || 'preserve')
const diffVisible = ref(false)
const currentDiff = ref<RewriteResult | null>(null)
const copiedMode = ref<string | null>(null)

function getModeLabel(mode: string): string {
  return rewriteModeLabels[mode] || mode
}

function getQualityLabel(key: string): string {
  return qualityLabels[key] || key
}

function qualityFillClass(key: string, value: number): string {
  if (key === 'over_sanitization') {
    // High over_sanitization is bad — invert the color logic
    if (value > 0.5) return 'fill-danger'
    if (value > 0.3) return 'fill-warning'
    return 'fill-success'
  }
  if (key === 'risk_reduction') {
    if (value >= 0.7) return 'fill-success'
    if (value >= 0.4) return 'fill-warning'
    return 'fill-danger'
  }
  if (value >= 0.7) return 'fill-primary'
  if (value >= 0.4) return 'fill-warning'
  return 'fill-danger'
}

async function copyText(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    copiedMode.value = activeTab.value
    ElMessage.success('已复制到剪贴板')
    setTimeout(() => {
      copiedMode.value = null
    }, 2000)
  } catch {
    ElMessage.error('复制失败，请手动复制')
  }
}

function openDiff(rw: RewriteResult) {
  currentDiff.value = rw
  diffVisible.value = true
}
</script>

<style scoped>
.rewrite-tabs {
  padding: 24px;
}

.rewrite-tabs :deep(.el-tabs__content) {
  padding: 20px;
}

.rewrite-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.rewritten-text-box {
  background: var(--color-bg);
  border-radius: 6px;
  padding: 16px;
  border: 1px solid var(--color-border);
}

.rewritten-text {
  font-size: 0.95rem;
  line-height: 1.8;
  color: var(--color-text);
}

.rewrite-actions {
  display: flex;
  gap: 8px;
}

.quality-scores {
  margin-top: 4px;
}

.rewrite-warnings {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.quality-title {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--color-text);
  margin-bottom: 10px;
}

.quality-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quality-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.quality-label {
  font-size: 0.8rem;
  color: var(--color-text-secondary);
  min-width: 70px;
}

.quality-bar-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.quality-bar {
  flex: 1;
  max-width: 200px;
  height: 6px;
  background: var(--color-border);
  border-radius: 3px;
  overflow: hidden;
}

.quality-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.4s ease;
}

.fill-primary { background: var(--color-primary); }
.fill-success { background: var(--color-success); }
.fill-warning { background: var(--color-warning); }
.fill-danger { background: var(--color-danger); }

.quality-value {
  font-size: 0.75rem;
  color: var(--color-text-secondary);
  min-width: 36px;
}

.changes-list {
  margin-top: 4px;
}

.change-item {
  padding: 10px;
  background: var(--color-bg);
  border-radius: 6px;
  margin-bottom: 8px;
  font-size: 0.85rem;
  line-height: 1.6;
}

.change-original,
.change-rewritten {
  margin-bottom: 4px;
}

.change-label {
  color: var(--color-text-secondary);
  font-size: 0.8rem;
}

.change-text-del {
  color: var(--color-danger);
  text-decoration: line-through;
}

.change-text-add {
  color: var(--color-success);
  font-weight: 500;
}

.change-reason {
  color: var(--color-text-secondary);
  font-size: 0.8rem;
  margin-top: 4px;
}
</style>
