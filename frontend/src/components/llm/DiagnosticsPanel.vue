<template>
  <div class="diagnostics-panel card">
    <div class="section-header">
      <h2 class="section-title">调用诊断</h2>
      <div class="header-actions">
        <el-button size="small" @click="refresh">刷新</el-button>
        <el-button size="small" type="danger" text @click="handleClear" :disabled="!store.diagnostics.length">
          清空
        </el-button>
      </div>
    </div>

    <div v-if="store.stats" class="stats-row">
      <span class="stat">
        总调用: <strong>{{ store.stats.total_calls }}</strong>
      </span>
      <span class="stat">
        成功率: <strong :class="store.stats.success_rate >= 90 ? 'text-success' : 'text-warning'">
          {{ store.stats.success_rate }}%
        </strong>
      </span>
      <span class="stat">
        平均耗时: <strong>{{ store.stats.avg_latency_ms }}ms</strong>
      </span>
    </div>

    <el-table
      v-if="store.diagnostics.length"
      :data="store.diagnostics"
      size="small"
      stripe
      style="width: 100%; margin-top: 12px"
    >
      <el-table-column label="时间" width="90">
        <template #default="{ row }">
          {{ formatTime(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column label="功能" width="100">
        <template #default="{ row }">
          {{ operationLabels[row.operation] || row.operation }}
        </template>
      </el-table-column>
      <el-table-column prop="model" label="模型" width="100" show-overflow-tooltip />
      <el-table-column label="状态" width="60">
        <template #default="{ row }">
          <el-tag :type="row.success ? 'success' : 'danger'" size="small">
            {{ row.success ? '成功' : '失败' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="耗时" width="70">
        <template #default="{ row }">{{ row.latency_ms }}ms</template>
      </el-table-column>
      <el-table-column label="重试" width="50" prop="retry_count" />
      <el-table-column label="错误" width="100" show-overflow-tooltip>
        <template #default="{ row }">
          <span v-if="row.error_type" class="text-danger">{{ row.error_type }}</span>
          <span v-else class="text-muted">-</span>
        </template>
      </el-table-column>
      <el-table-column label="降级" width="50">
        <template #default="{ row }">
          <el-tag v-if="row.fallback_used" type="warning" size="small">是</el-tag>
        </template>
      </el-table-column>
    </el-table>

    <p v-else class="empty-text">暂无调用记录。</p>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useLLMSettingsStore } from '../../stores/llmSettings'
import { operationLabels } from '../../types/llmSettings'

const store = useLLMSettingsStore()

onMounted(() => {
  refresh()
})

function formatTime(iso: string): string {
  try {
    const d = new Date(iso)
    return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch {
    return iso
  }
}

function refresh() {
  store.fetchDiagnostics()
  store.fetchStats()
}

async function handleClear() {
  await store.doClearDiagnostics()
}
</script>

<style scoped>
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.header-actions {
  display: flex;
  gap: 4px;
}

.stats-row {
  display: flex;
  gap: 20px;
  font-size: 0.85rem;
}

.stat strong {
  font-weight: 600;
}

.text-success { color: #67c23a; }
.text-warning { color: #e6a23c; }
.text-danger { color: #f56c6c; }
.text-muted { color: var(--color-text-secondary); }

.empty-text {
  font-size: 0.85rem;
  color: var(--color-text-secondary);
  text-align: center;
  padding: 16px 0;
}
</style>
