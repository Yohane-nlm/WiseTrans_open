<template>
  <div id="app">
    <el-container class="app-container">
      <el-header class="app-header">
        <div class="header-content">
          <div class="logo-group">
            <span class="logo">📚</span>
            <div class="title-group">
              <h1>WiseTrans - EPUB翻译工具</h1>
              <p>基于 AI 大语言模型的电子书翻译系统</p>
            </div>
          </div>
        </div>
      </el-header>
      <el-main class="app-main">
        <router-view />
      </el-main>
      <el-footer class="app-footer">
        <p>© 2025 EPUB Translation Tool</p>
      </el-footer>
    </el-container>
  </div>
</template>

<script setup>
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif, 'Apple Color Emoji', 'Segoe UI Emoji', 'Segoe UI Symbol';
  background: linear-gradient(135deg, #F5E6F1 0%, #E8F4F8 50%, #E8F5E9 100%);
  min-height: 100vh;
}

#app {
  min-height: 100vh;
}

.app-container {
  min-height: 100vh;
  background: transparent;
}

.app-header {
  background: rgba(255, 255, 255, 0.98);
  backdrop-filter: blur(20px);
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 40px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.3);
}

.header-content {
  max-width: 1400px;
  width: 100%;
}

.logo-group {
  display: flex;
  align-items: center;
  gap: 20px;
}

.logo {
  font-size: 48px;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-10px); }
}

.title-group h1 {
  font-size: 32px;
  background: linear-gradient(135deg, #E88DAC 0%, #6FA8DC 50%, #7CB992 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 4px;
  font-weight: 700;
  letter-spacing: -0.5px;
}

.title-group p {
  font-size: 15px;
  color: #606266;
  font-weight: 500;
}

.app-main {
  padding: 40px 20px;
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
}

.app-footer {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(20px);
  text-align: center;
  color: #606266;
  font-size: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-top: 1px solid rgba(255, 255, 255, 0.3);
  box-shadow: 0 -4px 24px rgba(0, 0, 0, 0.05);
  height: 60px !important;
}

@media (max-width: 768px) {
  .logo-group {
    flex-direction: column;
    text-align: center;
    gap: 12px;
  }
  
  .logo {
    font-size: 40px;
  }
  
  .title-group h1 {
    font-size: 24px;
  }
  
  .title-group p {
    font-size: 13px;
  }
  
  .app-main {
    padding: 20px 12px;
  }
}
</style>
