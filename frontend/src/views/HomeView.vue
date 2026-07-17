<template>
  <div class="home-view">
    <!-- Hero Section -->
    <section class="hero-section">
      <div class="container">
        <h1 class="hero-title">语镜</h1>
        <p class="hero-subtitle">看见一句话可能产生的另一种理解</p>
        <p class="hero-desc">
          在发送之前，让 AI 帮你检查文本中潜在的语用风险 —— 歧义、冒犯、误读，一一呈现。
        </p>
      </div>
    </section>

    <!-- Main Input Section -->
    <section class="input-section container">
      <div class="input-layout">
        <!-- Left: Text Input -->
        <div class="input-column">
          <div class="card input-card">
            <h2 class="section-title">输入文本</h2>
            <TextInputPanel
              v-model="store.inputText"
              :max-length="3000"
            />
            <div class="input-actions">
              <el-dropdown @command="handleExample">
                <el-button size="default">
                  载入示例
                  <el-icon class="el-icon--right"><ArrowDown /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item
                      v-for="(ex, idx) in examples"
                      :key="idx"
                      :command="idx"
                    >
                      <div class="example-item">
                        <span class="example-tag">{{ ex.tag }}</span>
                        {{ ex.text.slice(0, 30) }}...
                      </div>
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
              <div class="spacer"></div>
              <el-button
                type="primary"
                size="large"
                :loading="store.loading"
                :disabled="!canAnalyze"
                @click="handleAnalyze"
              >
                开始分析
              </el-button>
            </div>
          </div>
        </div>

        <!-- Right: Settings -->
        <div class="settings-column">
          <div class="card settings-card">
            <h2 class="section-title">语境设置</h2>

            <div class="setting-group">
              <label class="setting-label">使用场景</label>
              <SceneSelector v-model="store.scene" />
            </div>

            <div class="setting-group">
              <label class="setting-label">目标受众</label>
              <el-select v-model="store.audience" placeholder="选择受众" style="width: 100%">
                <el-option
                  v-for="(label, key) in audienceLabels"
                  :key="key"
                  :label="label"
                  :value="key"
                />
              </el-select>
            </div>

            <div class="setting-group">
              <label class="setting-label">关系类型</label>
              <el-select v-model="store.relationship" placeholder="选择关系" style="width: 100%">
                <el-option
                  v-for="(label, key) in relationshipLabels"
                  :key="key"
                  :label="label"
                  :value="key"
                />
              </el-select>
            </div>

            <div class="setting-group">
              <label class="setting-label">改写偏好</label>
              <div class="toggle-group">
                <div class="toggle-row">
                  <span class="toggle-text">保留情绪色彩</span>
                  <el-switch v-model="store.preserveEmotion" />
                </div>
                <div class="toggle-row">
                  <span class="toggle-text">保留表达风格</span>
                  <el-switch v-model="store.preserveStyle" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Privacy Notice -->
      <div class="privacy-notice">
        <el-icon><Lock /></el-icon>
        <span>您的文本仅用于分析，不会被存储或用于训练模型。所有数据在会话结束后清除。</span>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowDown, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useAnalysisStore } from '../stores/analysis'
import { audienceLabels, relationshipLabels } from '../types/analysis'
import type { Scene, Audience, Relationship } from '../types/analysis'
import TextInputPanel from '../components/TextInputPanel.vue'
import SceneSelector from '../components/SceneSelector.vue'

const store = useAnalysisStore()
const router = useRouter()

interface Example {
  text: string
  tag: string
  scene: Scene
  audience: Audience
  relationship: Relationship
}

const examples: Example[] = [
  {
    text: '这些外地人就是没素质，一来就把小区搞得乌烟瘴气。',
    tag: '群体泛化',
    scene: 'public_post',
    audience: 'general_public',
    relationship: 'unknown',
  },
  {
    text: '这么简单的东西你都做不好，你到底有没有脑子？',
    tag: '职场人格攻击',
    scene: 'workplace',
    audience: 'subordinate',
    relationship: 'power_higher',
  },
  {
    text: '他三个小时不回消息，肯定是在故意晾着我。',
    tag: '动机推断',
    scene: 'private_chat',
    audience: 'partner',
    relationship: 'close',
  },
  {
    text: '这个视频为了流量刻意使用猎奇标题和侮辱性叙事，对相关从业者极不尊重。',
    tag: '合理批评',
    scene: 'public_post',
    audience: 'general_public',
    relationship: 'unknown',
  },
]

const canAnalyze = computed(() => {
  return store.inputText.trim().length >= 2 && !store.loading
})

function handleExample(idx: number) {
  const ex = examples[idx]
  store.loadExample(ex.text, ex.scene, ex.audience, ex.relationship)
  ElMessage.info(`已载入示例：${ex.tag}`)
}

async function handleAnalyze() {
  if (!canAnalyze.value) return
  const success = await store.analyze()
  if (success) {
    router.push('/analysis')
  }
}
</script>

<style scoped>
.home-view {
  padding-bottom: 40px;
}

.hero-section {
  text-align: center;
  padding: 48px 0 32px;
}

.hero-title {
  font-size: 2.5rem;
  font-weight: 800;
  color: var(--color-primary);
  margin-bottom: 8px;
  letter-spacing: 0.05em;
}

.hero-subtitle {
  font-size: 1.1rem;
  color: var(--color-text-secondary);
  margin-bottom: 12px;
}

.hero-desc {
  font-size: 0.9rem;
  color: var(--color-text-secondary);
  max-width: 520px;
  margin: 0 auto;
  line-height: 1.6;
}

.input-section {
  margin-top: 8px;
}

.input-layout {
  display: grid;
  grid-template-columns: 1fr 360px;
  gap: 24px;
  align-items: start;
}

@media (max-width: 860px) {
  .input-layout {
    grid-template-columns: 1fr;
  }
}

.input-card {
  padding: 28px;
}

.settings-card {
  padding: 28px;
}

.input-actions {
  display: flex;
  align-items: center;
  margin-top: 16px;
  gap: 12px;
}

.spacer {
  flex: 1;
}

.example-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.85rem;
}

.example-tag {
  font-size: 0.7rem;
  background: var(--color-bg);
  color: var(--color-text-secondary);
  padding: 1px 6px;
  border-radius: 4px;
  white-space: nowrap;
}

.setting-group {
  margin-bottom: 20px;
}

.setting-group:last-child {
  margin-bottom: 0;
}

.setting-label {
  display: block;
  font-size: 0.85rem;
  font-weight: 500;
  color: var(--color-text);
  margin-bottom: 8px;
}

.toggle-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.toggle-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.toggle-text {
  font-size: 0.85rem;
  color: var(--color-text);
}

.privacy-notice {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 24px;
  padding: 12px 20px;
  font-size: 0.8rem;
  color: var(--color-text-secondary);
  background: var(--color-surface);
  border-radius: var(--radius);
  border: 1px solid var(--color-border);
}

.privacy-notice .el-icon {
  color: var(--color-success);
}
</style>
