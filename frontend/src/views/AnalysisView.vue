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

      <div class="card result-section context-section">
        <h3 class="section-title">文本类型与语境</h3>
        <p>{{ store.analysisResult.speech_act.explanation }}</p>
        <div v-if="store.analysisResult.entities.length" class="entity-list">
          <el-tag v-for="entity in store.analysisResult.entities" :key="entity.start">
            {{ entity.entity }} · {{ entity.stance }} · {{ entity.relation }}
          </el-tag>
        </div>
      </div>

      <div v-if="store.analysisResult.harmful_content_analysis.items.length" class="card result-section">
        <h3 class="section-title">内容安全风险</h3>
        <div v-for="item in store.analysisResult.harmful_content_analysis.items" :key="item.type" class="safety-item">
          <b>{{ item.label }}</b><span>「{{ item.span }}」</span>
          <p>{{ item.explanation }}</p><small>{{ item.contextual_dependency }}</small>
        </div>
      </div>

      <div v-if="store.analysisResult.factuality_analysis.fact_check_required" class="card result-section">
        <h3 class="section-title">事实核验</h3>
        <p v-for="claim in store.analysisResult.factuality_analysis.claims" :key="claim.claim">{{ claim.claim }}</p>
        <el-alert :title="store.analysisResult.factuality_analysis.fact_check.uncertainty || store.analysisResult.factuality_analysis.summary" type="warning" :closable="false" show-icon />
      </div>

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
      <div v-if="store.rewriteResults.length === 0" class="card result-section rewrite-action">
        <div>
          <h3 class="section-title">表达改写</h3>
          <p>改写会额外调用模型并执行一致性审查，可能需要 1–2 分钟。</p>
        </div>
        <el-button type="primary" :loading="store.loading" @click="store.rewrite()">
          生成三种改写
        </el-button>
      </div>
      <RewriteTabs
        v-if="store.rewriteResults.length > 0"
        :rewrites="store.rewriteResults"
        :original-text="store.inputText"
      />

      <!-- AI Disclaimer -->
      <el-alert
        title="本结果包含模型推断，仅供参考，不代表事实认定。"
        type="info"
        :closable="true"
        show-icon
        style="margin-top: 4px"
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
.entity-list { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
.safety-item { padding: 12px 0; border-bottom: 1px solid var(--color-border); }
.safety-item span { margin-left: 10px; color: var(--color-risk-high); }
.safety-item p { margin: 8px 0; }
.safety-item small { color: var(--color-text-secondary); }
.rewrite-action { display: flex; align-items: center; justify-content: space-between; gap: 20px; }
.rewrite-action p { margin: 0; color: var(--color-text-secondary); }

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
