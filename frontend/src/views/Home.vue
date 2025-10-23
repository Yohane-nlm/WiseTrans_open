<template>
  <div class="home">
    <div class="elegant-container">
      <!-- Left Sidebar -->
      <aside class="sidebar">
        <div class="sidebar-header">
          <div class="logo-icon">📚</div>
          <h3>翻译工作流</h3>
        </div>

        <nav class="steps-nav">
          <div 
            v-for="(step, index) in steps" 
            :key="index"
            class="step-item"
            :class="{
              'active': currentStep === index,
              'completed': currentStep > index
            }"
          >
            <div class="step-indicator">
              <div v-if="currentStep <= index" class="step-number">{{ index + 1 }}</div>
              <el-icon v-else><Check /></el-icon>
            </div>
            <div class="step-info">
              <div class="step-title">{{ step.title }}</div>
              <div class="step-desc">{{ step.description }}</div>
            </div>
            <div class="step-emoji">{{ step.emoji }}</div>
          </div>
        </nav>
      </aside>

      <!-- Right Content -->
      <main class="content-panel">
        <div class="content-wrapper">
          <!-- Step Content Here -->
          <div v-if="currentStep === 0" class="step-content">
            <h1>📤 上传书籍</h1>
            <p class="subtitle">选择您要翻译的 EPUB 文件</p>
            <el-upload
              drag
              :auto-upload="false"
              :on-change="handleFileSelect"
              accept=".epub"
              class="upload-area"
            >
              <el-icon class="upload-icon"><UploadFilled /></el-icon>
              <div>拖拽文件或点击上传</div>
            </el-upload>
            <div v-if="selectedFile" class="file-card">
              <p>{{ selectedFile.name }}</p>
              <el-button type="primary" @click="uploadFile" :loading="uploading">
                开始上传
              </el-button>
            </div>
          </div>

          <div v-if="currentStep === 1" class="step-content">
            <h1>📑 选择章节</h1>
            <p class="subtitle">选择您想要翻译的章节</p>
            
            <div v-if="loadingChapters" class="loading-container">
              <el-icon class="is-loading"><Loading /></el-icon>
              <p>加载章节中...</p>
            </div>

            <div v-else class="chapters-container">
              <div class="chapters-header">
                <el-checkbox 
                  :model-value="selectedChapterIndices.length === chapters.length"
                  :indeterminate="selectedChapterIndices.length > 0 && selectedChapterIndices.length < chapters.length"
                  @change="toggleAllChapters"
                >
                  全选 (已选择 {{ selectedChapterIndices.length }} / {{ chapters.length }} 章)
                </el-checkbox>
              </div>

              <div class="chapters-list">
                <div 
                  v-for="chapter in chapters" 
                  :key="chapter.index"
                  class="chapter-item"
                  :class="{ 'selected': selectedChapterIndices.includes(chapter.index) }"
                  @click="toggleChapter(chapter.index)"
                >
                  <el-checkbox 
                    :model-value="selectedChapterIndices.includes(chapter.index)"
                    @click.stop
                    @change="toggleChapter(chapter.index)"
                  />
                  <div class="chapter-content">
                    <div class="chapter-title">
                      <span class="chapter-number">第 {{ chapter.index + 1 }} 章</span>
                      <span class="chapter-name">{{ chapter.title }}</span>
                    </div>
                    <div class="chapter-preview">{{ chapter.preview }}</div>
                  </div>
                </div>
              </div>

              <el-button 
                type="primary" 
                size="large"
                @click="nextStep"
                :disabled="selectedChapterIndices.length === 0"
                class="continue-btn"
              >
                继续 (翻译 {{ selectedChapterIndices.length }} 章)
                <el-icon class="el-icon--right"><ArrowRight /></el-icon>
              </el-button>
            </div>
          </div>

          <div v-if="currentStep === 2" class="step-content">
            <h1>🔍 提取术语</h1>
            <p class="subtitle" v-if="!termsInfo">使用 NLP 技术自动识别书籍中的专有名词</p>
            
            <el-button 
              v-if="!termsInfo"
              type="primary" 
              size="large"
              @click="extractTerms" 
              :loading="extracting"
            >
              <el-icon><MagicStick /></el-icon>
              开始提取
            </el-button>
            
            <div v-if="termsInfo" class="terms-result">
              <el-alert
                title="提取完成！"
                type="success"
                :closable="false"
                show-icon
                class="success-banner"
              >
                <template #default>
                  成功提取 <strong>{{ termsInfo.total_terms }}</strong> 个专有名词
                </template>
              </el-alert>

              <!-- 术语分类统计 -->
              <div class="stats-section">
                <h3>📊 术语分类统计</h3>
                <div class="stats-grid">
                  <div 
                    v-for="(count, label) in termsInfo.terms_by_label" 
                    :key="label"
                    class="stat-card"
                  >
                    <div class="stat-icon">{{ getLabelIcon(label) }}</div>
                    <div class="stat-value">{{ count }}</div>
                    <div class="stat-label">{{ getLabelName(label) }}</div>
                  </div>
                </div>
              </div>

              <!-- 术语列表预览 -->
              <div class="terms-preview" v-if="termsInfo.terms && termsInfo.terms.length > 0">
                <h3>📝 术语预览（前 {{ Math.min(20, termsInfo.terms.length) }} 个）</h3>
                <div class="terms-list">
                  <el-tag
                    v-for="(term, index) in termsInfo.terms.slice(0, 20)"
                    :key="index"
                    :type="getTagType(term.label)"
                    size="large"
                    class="term-tag"
                  >
                    {{ term.text }}
                    <span class="term-label">{{ getLabelName(term.label) }}</span>
                  </el-tag>
                </div>
                <p class="terms-note" v-if="termsInfo.terms.length > 20">
                  还有 {{ termsInfo.terms.length - 20 }} 个术语未显示...
                </p>
              </div>

              <el-button 
                type="primary" 
                size="large"
                @click="nextStep"
                class="continue-btn"
              >
                继续下一步
                <el-icon class="el-icon--right"><ArrowRight /></el-icon>
              </el-button>
            </div>
          </div>

          <div v-if="currentStep === 3" class="step-content">
            <h1>🌐 翻译术语</h1>
            <p class="subtitle">使用 AI 模型翻译提取的专有名词</p>
            <el-form :model="termTranslationConfig" label-width="120px">
              <el-form-item label="API Key">
                <el-input 
                  v-model="termTranslationConfig.apiKey" 
                  type="password" 
                  show-password
                  placeholder="输入 API Key"
                />
              </el-form-item>
              <el-form-item label="模型">
                <el-input 
                  v-model="termTranslationConfig.model" 
                  placeholder="例如: gpt-4, qwen-flash"
                />
              </el-form-item>
              <el-form-item label="Base URL">
                <el-input 
                  v-model="termTranslationConfig.baseUrl" 
                  placeholder="例如: https://api.openai.com/v1"
                />
              </el-form-item>
              <el-form-item label="目标语言">
                <el-input v-model="termTranslationConfig.targetLanguage" />
              </el-form-item>
              <el-form-item label="批处理大小">
                <el-input-number 
                  v-model="termTranslationConfig.batchSize" 
                  :min="1" 
                  :max="50"
                />
              </el-form-item>
            </el-form>
            <el-button 
              type="primary" 
              size="large"
              @click="translateTerms" 
              :loading="translatingTerms"
            >
              <el-icon><Edit /></el-icon>
              开始翻译术语
            </el-button>

            <div v-if="termTranslationTask" class="task-progress">
              <el-progress 
                :percentage="Math.round((termTranslationTask.progress || 0) * 100)" 
                :status="termTranslationTask.status === 'failed' ? 'exception' : undefined"
              />
              <p>{{ termTranslationTask.message }}</p>
              <el-alert
                v-if="termTranslationTask.status === 'completed'"
                title="术语翻译完成！"
                type="success"
                :closable="false"
                show-icon
              />
              <el-alert
                v-if="termTranslationTask.status === 'failed'"
                :title="`翻译失败: ${termTranslationTask.error}`"
                type="error"
                :closable="false"
                show-icon
              />
              <el-button 
                v-if="termTranslationTask.status === 'completed'" 
                type="success" 
                size="large"
                @click="nextStep"
                class="continue-btn"
              >
                继续下一步
                <el-icon class="el-icon--right"><ArrowRight /></el-icon>
              </el-button>
            </div>
          </div>

          <div v-if="currentStep === 4" class="step-content">
            <h1>📖 翻译书籍</h1>
            <p class="subtitle">使用 RAG 技术翻译整本书籍，确保术语一致性</p>
            <el-form :model="bookTranslationConfig" label-width="120px">
              <el-form-item label="使用 RAG">
                <el-switch v-model="bookTranslationConfig.useRag" />
                <span class="form-tip">启用后会使用已翻译的术语表</span>
              </el-form-item>
              <el-form-item label="API Key">
                <el-input 
                  v-model="bookTranslationConfig.apiKey" 
                  type="password"
                  show-password
                  placeholder="输入 API Key"
                />
              </el-form-item>
              <el-form-item label="LLM 模型">
                <el-input 
                  v-model="bookTranslationConfig.model" 
                  placeholder="例如: gpt-4, qwen-flash"
                />
              </el-form-item>
              <el-form-item label="嵌入模型">
                <el-input 
                  v-model="bookTranslationConfig.embeddingModel" 
                  placeholder="例如: text-embedding-v4"
                />
              </el-form-item>
              <el-form-item label="Base URL">
                <el-input 
                  v-model="bookTranslationConfig.baseUrl" 
                  placeholder="例如: https://api.openai.com/v1"
                />
              </el-form-item>
              <el-form-item label="目标语言">
                <el-input v-model="bookTranslationConfig.targetLanguage" />
              </el-form-item>
            </el-form>
            <el-button 
              type="primary" 
              size="large"
              @click="translateBook" 
              :loading="translatingBook"
            >
              <el-icon><Reading /></el-icon>
              开始翻译书籍
            </el-button>

            <div v-if="bookTranslationTask" class="task-progress">
              <el-progress 
                :percentage="Math.round((bookTranslationTask.progress || 0) * 100)" 
                :status="bookTranslationTask.status === 'failed' ? 'exception' : undefined"
              />
              <p>{{ bookTranslationTask.message }}</p>
              <el-alert
                v-if="bookTranslationTask.status === 'completed'"
                title="书籍翻译完成！"
                type="success"
                :closable="false"
                show-icon
              />
              <el-alert
                v-if="bookTranslationTask.status === 'failed'"
                :title="`翻译失败: ${bookTranslationTask.error}`"
                type="error"
                :closable="false"
                show-icon
              />
              <el-button 
                v-if="bookTranslationTask.status === 'completed'" 
                type="success"
                size="large"
                @click="nextStep"
                class="continue-btn"
              >
                查看结果
                <el-icon class="el-icon--right"><ArrowRight /></el-icon>
              </el-button>
            </div>
          </div>

          <div v-if="currentStep === 5" class="step-content">
            <el-result
              icon="success"
              title="翻译完成！"
              sub-title="您的书籍已成功翻译"
            >
              <template #extra>
                <div class="download-section">
                  <h3>下载文件</h3>
                  <el-space direction="vertical" :size="15">
                    <el-button 
                      type="primary" 
                      size="large"
                      @click="downloadFile('translated_epub')"
                    >
                      <el-icon><Download /></el-icon>
                      下载翻译后的书籍
                    </el-button>
                    <el-button 
                      @click="downloadFile('terms_translated')"
                    >
                      下载翻译术语表
                    </el-button>
                    <el-button 
                      @click="downloadFile('terms')"
                    >
                      下载原始术语表
                    </el-button>
                  </el-space>
                </div>
                <el-divider />
                <el-button @click="resetWorkflow">
                  <el-icon><RefreshRight /></el-icon>
                  翻译新书籍
                </el-button>
              </template>
            </el-result>
          </div>
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled, Check, MagicStick, ArrowRight, Loading, Edit, Reading, Download, RefreshRight } from '@element-plus/icons-vue'
import api from '@/api'

const steps = [
  { title: '上传书籍', description: '选择 EPUB 文件', emoji: '📤' },
  { title: '选择章节', description: '选择需要翻译的章节', emoji: '📑' },
  { title: '提取术语', description: '识别专有名词', emoji: '🔍' },
  { title: '翻译术语', description: 'AI 智能翻译', emoji: '🌐' },
  { title: '翻译书籍', description: 'RAG 增强翻译', emoji: '📖' },
  { title: '完成', description: '下载结果', emoji: '✨' }
]

const currentStep = ref(0)
const selectedFile = ref(null)
const uploading = ref(false)
const bookId = ref(null)
const chapters = ref([])
const selectedChapterIndices = ref([])
const loadingChapters = ref(false)
const extracting = ref(false)
const termsInfo = ref(null)
const translatingTerms = ref(false)
const termTranslationTask = ref(null)
const translatingBook = ref(false)
const bookTranslationTask = ref(null)

const termTranslationConfig = ref({
  apiKey: '',
  model: 'qwen-flash',
  baseUrl: '',
  targetLanguage: '中文',
  batchSize: 20
})

const bookTranslationConfig = ref({
  useRag: true,
  apiKey: '',
  model: 'qwen-flash',
  embeddingModel: 'text-embedding-v4',
  baseUrl: '',
  targetLanguage: '中文'
})

const handleFileSelect = (file) => {
  selectedFile.value = file.raw
}

const getLabelName = (label) => {
  const labelMap = {
    'PERSON': '人名',
    'GPE': '地名',
    'ORG': '组织',
    'LOC': '位置',
    'WORK_OF_ART': '作品名'
  }
  return labelMap[label] || label
}

const getLabelIcon = (label) => {
  const iconMap = {
    'PERSON': '👤',
    'GPE': '🌍',
    'ORG': '🏢',
    'LOC': '📍',
    'WORK_OF_ART': '🎨'
  }
  return iconMap[label] || '📌'
}

const getTagType = (label) => {
  const typeMap = {
    'PERSON': 'primary',
    'GPE': 'success',
    'ORG': 'warning',
    'LOC': 'info',
    'WORK_OF_ART': 'danger'
  }
  return typeMap[label] || ''
}

const uploadFile = async () => {
  uploading.value = true
  try {
    const result = await api.uploadEPUB(selectedFile.value)
    bookId.value = result.book_id
    ElMessage.success('上传成功！')
    
    // Load chapters after upload
    await loadChapters()
    nextStep()
  } catch (error) {
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const loadChapters = async () => {
  loadingChapters.value = true
  try {
    const result = await api.getChapters(bookId.value)
    chapters.value = result.chapters
    // Select all chapters by default
    selectedChapterIndices.value = chapters.value.map((_, idx) => idx)
  } catch (error) {
    ElMessage.error('加载章节失败')
  } finally {
    loadingChapters.value = false
  }
}

const toggleChapter = (index) => {
  const pos = selectedChapterIndices.value.indexOf(index)
  if (pos > -1) {
    selectedChapterIndices.value.splice(pos, 1)
  } else {
    selectedChapterIndices.value.push(index)
  }
  // Keep array sorted
  selectedChapterIndices.value.sort((a, b) => a - b)
}

const toggleAllChapters = (checked) => {
  if (checked) {
    selectedChapterIndices.value = chapters.value.map((_, idx) => idx)
  } else {
    selectedChapterIndices.value = []
  }
}

const extractTerms = async () => {
  extracting.value = true
  try {
    const result = await api.extractTerms(bookId.value)
    termsInfo.value = result
    ElMessage.success('提取完成！')
  } catch (error) {
    ElMessage.error('提取失败')
  } finally {
    extracting.value = false
  }
}

const translateTerms = async () => {
  translatingTerms.value = true
  
  // Initialize task immediately to show progress bar
  termTranslationTask.value = {
    task_id: null,
    status: 'pending',
    progress: 0,
    message: '正在启动翻译任务...'
  }
  
  try {
    const result = await api.translateTerms(bookId.value, termsInfo.value.terms_file, termTranslationConfig.value)
    // Update task with actual task_id
    termTranslationTask.value = {
      ...result,
      progress: result.progress || 0,
      status: result.status || 'pending',
      message: result.message || '任务已创建'
    }
    ElMessage.info('术语翻译任务已开始...')
    pollTaskStatus(result.task_id, 'terms')
  } catch (error) {
    console.error('Term translation error:', error)
    const errorMsg = error.response?.data?.detail || error.message || '术语翻译任务启动失败'
    ElMessage.error(errorMsg)
    translatingTerms.value = false
    termTranslationTask.value = null
  }
}

const translateBook = async () => {
  translatingBook.value = true
  
  // Initialize task immediately to show progress bar
  bookTranslationTask.value = {
    task_id: null,
    status: 'pending',
    progress: 0,
    message: '正在启动翻译任务...'
  }
  
  try {
    const result = await api.translateBook(bookId.value, {
      ...bookTranslationConfig.value,
      chapterIndices: selectedChapterIndices.value
    })
    // Update task with actual task_id
    bookTranslationTask.value = {
      ...result,
      progress: result.progress || 0,
      status: result.status || 'pending',
      message: result.message || '任务已创建'
    }
    ElMessage.info('翻译任务已开始，请耐心等待...')
    pollTaskStatus(result.task_id, 'book')
  } catch (error) {
    console.error('Translation error:', error)
    const errorMsg = error.response?.data?.detail || error.message || '翻译任务启动失败'
    ElMessage.error(errorMsg)
    translatingBook.value = false
    bookTranslationTask.value = null
  }
}

const pollTaskStatus = async (taskId, taskType) => {
  // Flag to ensure notification is shown only once
  let notificationShown = false
  
  // Immediately poll once to get initial status
  const pollOnce = async () => {
    try {
      const status = await api.getTaskStatus(taskId)
      if (taskType === 'terms') {
        termTranslationTask.value = status
        if (status.status === 'completed') {
          translatingTerms.value = false
          if (!notificationShown) {
            notificationShown = true
            ElMessage.success('术语翻译完成！')
            // Auto refresh terms info
            await loadTermsInfo()
          }
          return true // Stop polling
        } else if (status.status === 'failed') {
          translatingTerms.value = false
          if (!notificationShown) {
            notificationShown = true
            ElMessage.error(`术语翻译失败: ${status.error || '未知错误'}`)
          }
          return true // Stop polling
        }
      } else {
        bookTranslationTask.value = status
        if (status.status === 'completed') {
          translatingBook.value = false
          if (!notificationShown) {
            notificationShown = true
            ElMessage({
              message: '书籍翻译完成！可以下载翻译后的文件了。',
              type: 'success',
              duration: 5000,
              showClose: true
            })
          }
          return true // Stop polling
        } else if (status.status === 'failed') {
          translatingBook.value = false
          if (!notificationShown) {
            notificationShown = true
            ElMessage.error(`书籍翻译失败: ${status.error || '未知错误'}`)
          }
          return true // Stop polling
        }
      }
      return false // Continue polling
    } catch (error) {
      console.error('Error polling task status:', error)
      // Don't stop polling on network errors, continue trying
      return false
    }
  }

  // Poll immediately
  if (await pollOnce()) {
    return
  }

  // Continue polling every 1 second
  const interval = setInterval(async () => {
    if (await pollOnce()) {
      clearInterval(interval)
    }
  }, 1000)
}

const downloadFile = (fileType) => {
  const url = api.getDownloadUrl(bookId.value, fileType)
  // 使用 a 标签下载，避免打开新窗口
  const link = document.createElement('a')
  link.href = url
  link.download = '' // 让浏览器决定文件名
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}

const nextStep = () => {
  if (currentStep.value < 5) currentStep.value++
}

const resetWorkflow = () => {
  currentStep.value = 0
  selectedFile.value = null
  bookId.value = null
  termsInfo.value = null
  termTranslationTask.value = null
  bookTranslationTask.value = null
}
</script>

<style scoped>
.home {
  width: 100%;
  min-height: calc(100vh - 200px);
}

.elegant-container {
  display: flex;
  height: calc(100vh - 200px);
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(20px);
  border-radius: 24px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.sidebar {
  width: 320px;
  background: linear-gradient(180deg, #E88DAC 0%, #7DAED5 100%);
  padding: 32px 0;
  overflow-y: auto;
  overflow-x: hidden;
}

/* Custom scrollbar for sidebar */
.sidebar::-webkit-scrollbar {
  width: 6px;
}

.sidebar::-webkit-scrollbar-track {
  background: rgba(255, 255, 255, 0.1);
  border-radius: 3px;
}

.sidebar::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.3);
  border-radius: 3px;
  transition: background 0.3s ease;
}

.sidebar::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.5);
}

.sidebar-header {
  text-align: center;
  padding: 0 32px 32px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.2);
}

.logo-image {
  width: 80px;
  height: 80px;
  margin-bottom: 16px;
  filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.2));
}

.logo-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.sidebar-header h3 {
  color: white;
  font-size: 20px;
  font-weight: 600;
  margin: 0;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.15);
}

.steps-nav {
  padding: 24px 16px;
}

.step-item {
  display: flex;
  align-items: center;
  padding: 20px 16px;
  margin-bottom: 12px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.05);
  transition: all 0.3s ease;
}

.step-item.active {
  background: rgba(255, 255, 255, 0.95);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
}

.step-indicator {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 16px;
  background: rgba(255, 255, 255, 0.2);
}

.step-item.active .step-indicator {
  background: linear-gradient(135deg, #E88DAC 0%, #7DAED5 100%);
}

.step-number {
  color: white;
  font-size: 18px;
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.15);
}

.step-info {
  flex: 1;
}

.step-title {
  font-size: 16px;
  font-weight: 600;
  color: #ffffff;
  margin-bottom: 4px;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.step-item.active .step-title {
  color: #303133;
  text-shadow: none;
}

.step-desc {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.95);
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.step-item.active .step-desc {
  color: #909399;
  text-shadow: none;
}

.step-emoji {
  font-size: 24px;
  opacity: 0.8;
}

.content-panel {
  flex: 1;
  overflow-y: auto;
  background: linear-gradient(135deg, #f5f7fa 0%, #f0f2f5 100%);
}

.content-wrapper {
  padding: 48px 64px;
  max-width: 900px;
  margin: 0 auto;
}

.step-content {
  text-align: center;
}

.step-content h1 {
  font-size: 36px;
  color: #303133;
  margin-bottom: 16px;
}

.subtitle {
  font-size: 18px;
  color: #909399;
  margin-bottom: 32px;
}

.upload-area {
  margin: 32px 0;
}

.upload-icon {
  font-size: 72px;
  color: #E88DAC;
  margin-bottom: 16px;
}

.file-card,
.result-box {
  background: white;
  padding: 24px;
  border-radius: 16px;
  margin-top: 24px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
}

.el-form {
  max-width: 600px;
  margin: 32px auto;
  text-align: left;
  background: white;
  padding: 32px;
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
}

.form-tip {
  margin-left: 10px;
  color: #909399;
  font-size: 12px;
}

.task-progress {
  margin-top: 30px;
  padding: 24px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
}

.task-progress p {
  margin: 16px 0;
  color: #606266;
  font-size: 14px;
}

.task-progress .el-alert {
  margin-top: 16px;
}

.download-section {
  margin: 20px 0;
}

.download-section h3 {
  margin-bottom: 20px;
  color: #303133;
  font-size: 20px;
}

.el-button {
  margin-top: 16px;
}

/* Terms Result Section */
.terms-result {
  max-width: 800px;
  margin: 0 auto;
}

.success-banner {
  margin-bottom: 32px;
  border-radius: 12px;
  font-size: 16px;
}

.stats-section {
  margin-bottom: 32px;
}

.stats-section h3 {
  font-size: 20px;
  color: #303133;
  margin-bottom: 20px;
  font-weight: 600;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.stat-card {
  background: white;
  padding: 24px;
  border-radius: 16px;
  text-align: center;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
  transition: all 0.3s ease;
  cursor: default;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.1);
}

.stat-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 36px;
  font-weight: 700;
  color: #E88DAC;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

/* Terms Preview Section */
.terms-preview {
  background: white;
  padding: 32px;
  border-radius: 20px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
  margin-bottom: 32px;
}

.terms-preview h3 {
  font-size: 20px;
  color: #303133;
  margin-bottom: 20px;
  font-weight: 600;
  text-align: left;
}

.terms-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
}

.term-tag {
  padding: 8px 16px;
  font-size: 14px;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.term-label {
  font-size: 12px;
  opacity: 0.8;
  background: rgba(255, 255, 255, 0.3);
  padding: 2px 8px;
  border-radius: 4px;
}

.terms-note {
  text-align: center;
  color: #909399;
  font-size: 14px;
  margin-top: 16px;
}

.continue-btn {
  margin-top: 24px;
}

/* Chapter Selection Styles */
.loading-container {
  text-align: center;
  padding: 48px;
  color: #909399;
}

.loading-container .el-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.chapters-container {
  max-width: 900px;
  margin: 0 auto;
}

.chapters-header {
  background: white;
  padding: 20px 24px;
  border-radius: 12px 12px 0 0;
  border-bottom: 2px solid #f0f2f5;
  font-weight: 600;
}

.chapters-list {
  background: white;
  border-radius: 0 0 12px 12px;
  max-height: 500px;
  overflow-y: auto;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
}

.chapter-item {
  display: flex;
  align-items: flex-start;
  padding: 20px 24px;
  border-bottom: 1px solid #f0f2f5;
  cursor: pointer;
  transition: all 0.2s ease;
}

.chapter-item:last-child {
  border-bottom: none;
}

.chapter-item:hover {
  background: #f5f7fa;
}

.chapter-item.selected {
  background: #ecf5ff;
}

.chapter-content {
  flex: 1;
  margin-left: 12px;
}

.chapter-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.chapter-number {
  display: inline-block;
  background: linear-gradient(135deg, #E88DAC 0%, #7DAED5 100%);
  color: white;
  padding: 2px 12px;
  border-radius: 12px;
  font-size: 14px;
  margin-right: 8px;
}

.chapter-name {
  color: #303133;
}

.chapter-preview {
  font-size: 14px;
  color: #909399;
  line-height: 1.6;
  margin-top: 4px;
}

</style>
