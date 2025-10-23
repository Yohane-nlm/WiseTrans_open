export default {
  // Backend API base URL
  apiBaseUrl: import.meta.env.VITE_API_URL || '/api',
  
  // Default models
  defaultLLMModel: 'qwen-flash',
  defaultEmbeddingModel: 'text-embedding-v4',
  
  // Translation settings
  defaultTargetLanguage: '中文',
  defaultBatchSize: 20,
  
  // File upload settings
  maxFileSize: 50 * 1024 * 1024, // 50MB
  allowedExtensions: ['.epub'],
  
  // Task polling interval (ms)
  taskPollingInterval: 2000,
  
  // UI settings
  stepsCount: 5,
  
  // Available models (for dropdown)
  availableModels: [
    { label: 'OpenAI GPT-4', value: 'gpt-4' },
    { label: 'OpenAI GPT-3.5 Turbo', value: 'gpt-3.5-turbo' },
    { label: '通义千问 Flash', value: 'qwen-flash' },
    { label: '通义千问 Plus', value: 'qwen-plus' },
    { label: '通义千问 Max', value: 'qwen-max' },
    { label: 'Ollama Qwen 0.6B', value: 'qwen3:0.6b' },
  ],
  
  availableEmbeddingModels: [
    { label: 'OpenAI Text Embedding', value: 'text-embedding-ada-002' },
    { label: '通义千问 Embedding V4', value: 'text-embedding-v4' },
    { label: '通义千问 Embedding V3', value: 'text-embedding-v3' },
  ]
}
