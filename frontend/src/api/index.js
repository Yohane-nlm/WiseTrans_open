import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 300000, // 5 minutes for long operations
  headers: {
    'Content-Type': 'application/json'
  }
})

export default {
  // Upload EPUB file
  async uploadEPUB(file) {
    const formData = new FormData()
    formData.append('file', file)
    const response = await apiClient.post('/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    return response.data
  },

  // Get chapters information
  async getChapters(bookId) {
    const response = await apiClient.get(`/chapters/${bookId}`)
    return response.data
  },

  // Extract terms
  async extractTerms(bookId) {
    const response = await apiClient.post('/extract-terms', { book_id: bookId })
    return response.data
  },

  // Translate terms
  async translateTerms(bookId, termsFile, options = {}) {
    const response = await apiClient.post('/translate-terms', {
      book_id: bookId,
      terms_file: termsFile,
      model: options.model,
      base_url: options.baseUrl,
      api_key: options.apiKey,
      target_language: options.targetLanguage || '中文',
      batch_size: options.batchSize || 20
    }, {
      timeout: 30000 // 30 seconds - only for task creation
    })
    return response.data
  },

  // Translate book
  async translateBook(bookId, options = {}) {
    const response = await apiClient.post('/translate-book', {
      book_id: bookId,
      glossary_file: options.glossaryFile,
      model: options.model,
      embedding_model: options.embeddingModel,
      base_url: options.baseUrl,
      api_key: options.apiKey,
      target_language: options.targetLanguage || '中文',
      use_rag: options.useRag !== false,
      chapter_indices: options.chapterIndices
    }, {
      timeout: 30000 // 30 seconds - only for task creation, not the actual translation
    })
    return response.data
  },

  // Get task status
  async getTaskStatus(taskId) {
    const response = await apiClient.get(`/task/${taskId}`)
    return response.data
  },

  // Get translation progress
  async getProgress(bookId) {
    const response = await apiClient.get(`/progress/${bookId}`)
    return response.data
  },

  // Download file
  getDownloadUrl(bookId, fileType) {
    return `${API_BASE_URL}/download/${bookId}/${fileType}`
  },

  // Delete book
  async deleteBook(bookId) {
    const response = await apiClient.delete(`/book/${bookId}`)
    return response.data
  },

  // Health check
  async healthCheck() {
    const response = await apiClient.get('/health')
    return response.data
  }
}
