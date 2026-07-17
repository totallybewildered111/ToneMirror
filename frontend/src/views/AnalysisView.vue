<template>
  <div class="analysis-view container">
    <!-- Back Button -->
    <div class="back-bar">
      <el-button text @click="goBack">
        <el-icon><ArrowLeft /></el-icon>
        返回首页
      </el-button>
      <el-button
        v-if="store.analysisResult"
        size="small"
        @click="handleReanalyze"
        :loading="store.loading"
      >
        重新分析
      </el-button>
    </div>

    <!-- Loading State -->
    <div v-if="store.loading" class="loading-state">
      <el-icon class="is-loading" :size="32"><Loading /></el-icon>
      <p>正在分析文本，请稍候...</p>
    </div>

    <!-- Error State -->
    <div v-else-if="store.error" class="error-state card">
      <el-icon :size="24" color="#ef4444"><CircleCloseFilled /></el-icon>
      <p>{{ store.error }}</p>
      <el-button type="primary" @click="handleReanalyze">重试</el-button>
    </div>

    <!-- Results -->
    <div v-else-if="store.analysisResult" class="results-layout">
      <!-- Risk Summary -->
      <RiskSummary :analysis-result="store.analysisResult" />

      <!-- Highlighted Text -->
      <div class="card result-section">
        <h3 class="section-title">风险标注文本</h3>
        <HighlightedText
          :text="store.inputText"
          :risk-items="store.analysisResult.risk_items"
        />
      </div>

      <!-- Two Column: Emotion + Tendency -->
      <div class="two-col">
        <EmotionPanel :emotion="store.analysisResult.emotion" />
        <TendencyChart :tendencies="store.analysisResult.tendencies" />
      </div>

      <!-- Risk Items -->
      <div class="card result-section">
        <h3 class="section-title">风险项详情</h3>
        <RiskItemList :risk-items="store.analysisResult.risk_items" />
      </div>

      <!-- Audience Reactions -->
      <div class="card result-section">
        <AudienceReactions :reactions="store.analysisResult.audience_reactions" />
      </div>

      <!-- Conflict Path -->
      <ConflictPath
        v-if="store.analysisResult.conflict_path?.length"
        :path="store.analysisResult.conflict_path"
      />

      <!-- Rewrite Tabs -->
      <RewriteTabs
        v-if="store.rewriteResults.length > 0"
        :rewrites="store.rewriteResults"
        :original-text="store.inputText"
      />
    </div>

    <!-- No Results -->
    <div v-else class="empty-state">
      <p>暂无分析结果</p>
      <el-button type="primary" @click="goBack">返回首页</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Loading, CircleCloseFilled } from '@element-plus/icons-vue'
import { useAnalysisStore } from '../stores/analysis'
import RiskSummary from '../components/RiskSummary.vue'
import HighlightedText from '../components/HighlightedText.vue'
import EmotionPanel from '../components/EmotionPanel.vue'
import TendencyChart from '../components/TendencyChart.vue'
import RiskItemList from '../components/RiskItemList.vue'
import AudienceReactions from '../components/AudienceReactions.vue'
import ConflictPath from '../components/ConflictPath.vue'
import RewriteTabs from '../components/RewriteTabs.vue'

const store = useAnalysisStore()
const router = useRouter()

onMounted(() => {
  if (!store.hasResults && !store.loading) {
    router.replace('/')
  }
})

function goBack() {
  router.push('/')
}

async function handleReanalyze() {
  const success = await store.analyze()
  if (!success) {
    // Error is handled by the store
  }
}
</script>

<style scoped>
.analysis-view {
  padding-bottom: 40px;
}

.back-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 80px 0;
  color: var(--color-text-secondary);
}

.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 40px;
  text-align: center;
}

.results-layout {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.result-section {
  padding: 24px;
}

.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

@media (max-width: 768px) {
  .two-col {
    grid-template-columns: 1fr;
  }
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 80px 0;
  color: var(--color-text-secondary);
}
</style>
