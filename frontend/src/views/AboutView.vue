<template>
  <div class="about-view container">
    <div class="about-content">
      <h1 class="about-title">关于语镜</h1>
      <p class="about-tagline">看见一句话可能产生的另一种理解</p>

      <section class="about-section card">
        <h2 class="section-title">核心理念</h2>
        <p>
          语言不只是传递信息，还承载着情绪、立场和关系信号。同一句话在不同的场景、面对不同的受众，可能被解读出截然不同的含义。
        </p>
        <p>
          语镜的核心理念是：在文本发出之前，帮助写作者看见自己的表达可能被如何理解。这不是审查，不是纠错，而是提供一面"语用之镜" —— 让你更清楚地认识自己话语的社会效果。
        </p>
      </section>

      <section class="about-section card">
        <h2 class="section-title">语镜能做什么</h2>
        <ul class="feature-list">
          <li>
            <span class="feature-icon">&#x2713;</span>
            <div>
              <strong>识别语用风险</strong>
              <p>检测文本中可能引起误解、冒犯或冲突的表达模式，如以偏概全、贴标签、读心术等认知偏差。</p>
            </div>
          </li>
          <li>
            <span class="feature-icon">&#x2713;</span>
            <div>
              <strong>分析认知倾向</strong>
              <p>通过七个维度呈现文本的思维特征，帮助你了解自己的表达习惯。</p>
            </div>
          </li>
          <li>
            <span class="feature-icon">&#x2713;</span>
            <div>
              <strong>预测受众反应</strong>
              <p>根据你选择的场景和关系，模拟不同受众可能的理解和情绪反应。</p>
            </div>
          </li>
          <li>
            <span class="feature-icon">&#x2713;</span>
            <div>
              <strong>提供改写建议</strong>
              <p>三种改写模式 —— 原意优先、平衡表达、公开发布 —— 在保留你立场和情绪的前提下降低风险。</p>
            </div>
          </li>
        </ul>
      </section>

      <section class="about-section card">
        <h2 class="section-title">语镜不会做什么</h2>
        <ul class="feature-list no-list">
          <li>
            <span class="feature-icon">&#x2717;</span>
            <div>
              <strong>不做内容审查</strong>
              <p>语镜不会判断你的观点对错，也不会建议你改变立场。它只关注表达方式的社会效果。</p>
            </div>
          </li>
          <li>
            <span class="feature-icon">&#x2717;</span>
            <div>
              <strong>不替代你的判断</strong>
              <p>所有分析和改写建议仅供参考，最终是否修改、如何修改，完全由你决定。</p>
            </div>
          </li>
          <li>
            <span class="feature-icon">&#x2717;</span>
            <div>
              <strong>不保证100%准确</strong>
              <p>语言理解具有主观性，AI 分析存在误差。分析结果是一种参考视角，不是确定结论。</p>
            </div>
          </li>
        </ul>
      </section>

      <section class="about-section card">
        <h2 class="section-title">隐私承诺</h2>
        <p>
          语镜重视你的隐私。你输入的文本仅用于当次分析，不会被存储到数据库，不会被用于模型训练。
          分析完成后，服务端不保留任何文本数据。所有处理在内存中完成，会话结束后即清除。
        </p>
      </section>

      <section class="about-section card">
        <h2 class="section-title">技术栈</h2>
        <div class="tech-grid">
          <div class="tech-item">
            <span class="tech-label">前端</span>
            <span class="tech-value">Vue 3 + TypeScript + Vite</span>
          </div>
          <div class="tech-item">
            <span class="tech-label">UI</span>
            <span class="tech-value">Element Plus</span>
          </div>
          <div class="tech-item">
            <span class="tech-label">图表</span>
            <span class="tech-value">ECharts</span>
          </div>
          <div class="tech-item">
            <span class="tech-label">状态管理</span>
            <span class="tech-value">Pinia</span>
          </div>
          <div class="tech-item">
            <span class="tech-label">后端</span>
            <span class="tech-value">Python + FastAPI</span>
          </div>
          <div class="tech-item">
            <span class="tech-label">AI</span>
            <span class="tech-value">LLM 驱动分析</span>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
// About page - static content
</script>

<style scoped>
.about-view {
  max-width: 760px;
  padding-bottom: 40px;
}

.about-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.about-title {
  font-size: 2rem;
  font-weight: 800;
  color: var(--color-primary);
  margin-bottom: 4px;
}

.about-tagline {
  font-size: 1rem;
  color: var(--color-text-secondary);
  margin-top: -16px;
  margin-bottom: 8px;
}

.about-section {
  padding: 28px;
}

.about-section p {
  font-size: 0.95rem;
  line-height: 1.8;
  color: var(--color-text);
  margin-bottom: 12px;
}

.about-section p:last-child {
  margin-bottom: 0;
}

.feature-list {
  list-style: none;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.feature-list li {
  display: flex;
  gap: 14px;
  align-items: flex-start;
}

.feature-icon {
  font-size: 1rem;
  color: var(--color-success);
  margin-top: 3px;
  flex-shrink: 0;
}

.no-list .feature-icon {
  color: var(--color-text-secondary);
}

.feature-list li strong {
  font-size: 0.95rem;
  color: var(--color-text);
  display: block;
  margin-bottom: 4px;
}

.feature-list li p {
  font-size: 0.85rem;
  color: var(--color-text-secondary);
  line-height: 1.6;
  margin: 0;
}

.tech-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
}

.tech-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px;
  background: var(--color-bg);
  border-radius: 6px;
}

.tech-label {
  font-size: 0.75rem;
  color: var(--color-text-secondary);
  font-weight: 500;
}

.tech-value {
  font-size: 0.9rem;
  color: var(--color-text);
  font-weight: 600;
}
</style>
