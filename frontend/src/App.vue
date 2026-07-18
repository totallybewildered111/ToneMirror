<template>
  <div class="app-layout">
    <header class="app-header">
      <div class="header-inner container">
        <router-link to="/" class="logo-link">
          <span class="logo-text">语镜</span>
          <span class="logo-subtitle">看见一句话可能产生的另一种理解</span>
        </router-link>
        <nav class="header-nav">
          <router-link to="/" class="nav-link" active-class="nav-active" :class="{ 'nav-active': $route.path === '/' }">
            首页
          </router-link>
          <router-link to="/about" class="nav-link" active-class="nav-active">
            关于
          </router-link>
          <router-link to="/llm-settings" class="nav-link" active-class="nav-active">
            模型设置
          </router-link>
        </nav>
      </div>
    </header>
    <main class="app-main">
      <router-view />
    </main>
    <footer class="app-footer">
      <div class="container">
        <p class="footer-text">语镜 ToneMirror &mdash; 文本语用风险分析工具</p>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
// App root component
</script>

<style scoped>
.app-layout {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.app-header {
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 60px;
}

.logo-link {
  display: flex;
  align-items: baseline;
  gap: 12px;
  text-decoration: none;
}

.logo-text {
  font-size: 1.375rem;
  font-weight: 700;
  color: var(--color-primary);
  letter-spacing: 0.02em;
}

.logo-subtitle {
  font-size: 0.8rem;
  color: var(--color-text-secondary);
  display: none;
}

@media (min-width: 640px) {
  .logo-subtitle {
    display: inline;
  }
}

.header-nav {
  display: flex;
  gap: 8px;
}

.nav-link {
  padding: 6px 16px;
  border-radius: 6px;
  font-size: 0.9rem;
  color: var(--color-text-secondary);
  transition: all 0.2s;
  text-decoration: none;
}

.nav-link:hover {
  color: var(--color-text);
  background: var(--color-bg);
}

.nav-active {
  color: var(--color-primary) !important;
  background: #eff6ff;
  font-weight: 500;
}

.app-main {
  flex: 1;
  padding: 32px 0;
}

.app-footer {
  padding: 24px 0;
  border-top: 1px solid var(--color-border);
  text-align: center;
}

.footer-text {
  font-size: 0.8rem;
  color: var(--color-text-secondary);
}
</style>
