# 📚 WiseTrans

<div align="center">

**智译 - 智能 EPUB 电子书翻译工具**


*使用 AI 和 RAG 技术，实现（也许）专业级的 EPUB 电子书翻译*

**WiseTrans** = Wise (智慧) + Translation (翻译)

[功能特性](#-核心特性) •
[快速开始](#-快速开始) •
[使用文档](#-使用指南) •

</div>

---

## ✨ 核心特性

### 🎯 智能翻译

- **RAG 增强翻译** - 使用向量检索技术确保术语翻译一致性
- **上下文感知** - 自动生成章节摘要，维护故事连贯性
- **混合检索** - 结合关键词匹配和语义检索，精准定位相关术语

### 🎨 双模式界面

- **Web 界面** - 现代化的 Vue3 单页应用，操作直观友好
- **命令行工具** - 灵活的 CLI 工具，适合自动化和批处理

### 🔧 专业功能

- **术语管理** - 自动提取和翻译专有名词（人名、地名、组织等）
- **进度跟踪** - 支持断点续传，随时恢复翻译任务
- **缓存机制** - 智能缓存已翻译内容，避免重复翻译
- **章节选择** - 灵活选择需要翻译的章节范围

### 🚀 技术优势

- **多模型支持** - OpenAI、Ollama、阿里云通义千问等多种 LLM
- **模块化设计** - 清晰的代码架构，易于扩展和维护
- **生产就绪** - 完善的错误处理和日志系统
- **开箱即用** - 一键启动脚本，快速部署

---

## 📸 界面预览

### Web 界面

<div align="center">

#### 主界面
![主界面](screenshots/main-interface.png)
*现代化的 Vue3 单页应用，操作直观友好*

#### 术语管理
![术语管理](screenshots/term-management.png)
*智能提取和管理专有名词*

</div>

---

## 🎬 快速开始

### 前置要求

- Python 3.8+
- Node.js 16+
- 足够的磁盘空间用于存储向量数据库

### 🚀 一键启动（推荐）

```bash
# 克隆项目
git clone <repository_url>

# 配置 API Key（编辑 config.json）
cp config.json.example config.json
# 编辑 config.json，填入你的 API Key

# 一键启动
./scripts/start.sh
```

启动后访问：**http://localhost:3000**

### 📦 手动安装

#### 1. 安装后端依赖

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 下载 spaCy 英文模型
python -m spacy download en_core_web_sm
```

#### 2. 安装前端依赖

```bash
cd frontend
npm install
cd ..
```

#### 3. 启动服务

```bash
# 启动后端（终端 1）
python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000

# 启动前端（终端 2）
cd frontend
npm run dev
```

---

## 📖 使用指南

### 🌐 Web 界面使用

#### 1. 上传书籍
- 访问 http://localhost:3000
- 点击"选择文件"上传 EPUB 文件
- 系统自动提取书籍信息和章节列表

#### 2. 提取术语
- 点击"提取术语"按钮
- 系统使用 NLP 技术自动识别专有名词

#### 3. 翻译术语
- 上传或使用已提取的术语文件
- 点击"翻译术语"开始批量翻译

#### 4. 翻译书籍
- 选择需要翻译的章节范围
- 系统自动使用 RAG 技术进行翻译
- 翻译完成后下载 EPUB 文件

### 💻 命令行使用

#### 完整流程（推荐）

```bash
python cli/translate_complete.py your_book.epub
```

系统将自动完成：
1. 术语提取
2. 术语翻译  
3. 书籍翻译

#### 分步执行

```bash
# 步骤 1: 提取术语
python cli/extract_terms.py your_book.epub

# 步骤 2: 翻译术语
python cli/translate_terms.py your_book_terms.csv \
    --model qwen-flash \
    --target-language 中文

# 步骤 3: 翻译书籍
python cli/translate_book.py your_book.epub \
    --glossary your_book_terms_translated.csv \
    --max-chapters 10
```

#### 高级选项

```bash
# 使用自定义模型
python cli/translate_complete.py book.epub \
    --model gpt-4o-mini \
    --api-key sk-xxx \
    --base-url https://api.openai.com/v1

# 使用本地 Ollama
python cli/translate_complete.py book.epub \
    --model qwen3:0.6b \
    --base-url http://localhost:11434/v1 \
    --api-key ollama

# 只翻译前 5 章
python cli/translate_book.py book.epub --max-chapters 5
```

---

## 🏗️ 技术架构

### 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        前端层 (Vue 3)                        │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐           │
│  │  上传页面  │  │  翻译页面  │  │  历史页面  │           │
│  └────────────┘  └────────────┘  └────────────┘           │
└────────────────────────┬────────────────────────────────────┘
                         │ REST API
┌────────────────────────▼────────────────────────────────────┐
│                      后端层 (FastAPI)                        │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐           │
│  │  API 路由  │  │  任务管理  │  │  文件管理  │           │
│  └────────────┘  └────────────┘  └────────────┘           │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                       核心层 (业务逻辑)                       │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐           │
│  │  术语提取  │  │  术语翻译  │  │  书籍翻译  │           │
│  │  (NER)     │  │  (LLM)     │  │  (RAG)     │           │
│  └────────────┘  └────────────┘  └────────────┘           │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                      数据层 & 外部服务                        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐      │
│  │ ChromaDB │ │   LLM    │ │  spaCy  │ │   File   │      │
│  │  向量库  │ │   API    │ │   NER   │ │  Storage │      │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘      │
└─────────────────────────────────────────────────────────────┘
```

### 翻译流程

```
EPUB 文件
    ↓
┌───────────────────────────────────┐
│  1. 术语提取 (Term Extraction)    │
│     - spaCy NER 识别实体          │
│     - 智能去重和标准化             │
└──────────────┬────────────────────┘
               ↓
        terms.csv
               ↓
┌───────────────────────────────────┐
│  2. 术语翻译 (Term Translation)   │
│     - LLM 批量翻译                │
│     - 保持术语一致性               │
└──────────────┬────────────────────┘
               ↓
    terms_translated.csv
               ↓
┌───────────────────────────────────┐
│  3. 书籍翻译 (Book Translation)   │
│     ┌─────────────────────────┐  │
│     │ RAG 检索（术语库）       │  │
│     │ ├─ 关键词匹配            │  │
│     │ └─ 向量相似度检索        │  │
│     └─────────────────────────┘  │
│     ┌─────────────────────────┐  │
│     │ 上下文管理               │  │
│     │ ├─ 章节摘要生成          │  │
│     │ └─ 累积上下文维护        │  │
│     └─────────────────────────┘  │
│     ┌─────────────────────────┐  │
│     │ 逐段翻译 + 缓存          │  │
│     └─────────────────────────┘  │
└──────────────┬────────────────────┘
               ↓
      translated.epub
```

### 核心技术栈

#### 后端技术
- **FastAPI** - 高性能 Web 框架
- **spaCy** - 自然语言处理和实体识别
- **LangChain** - LLM 应用开发框架
- **ChromaDB** - 向量数据库
- **EbookLib** - EPUB 文件处理
- **BeautifulSoup4** - HTML 解析

#### 前端技术
- **Vue 3** - 渐进式 JavaScript 框架
- **Element Plus** - UI 组件库
- **Vue Router** - 路由管理
- **Axios** - HTTP 客户端
- **Vite** - 构建工具

#### AI 服务
- **OpenAI API** - GPT 系列模型
- **阿里云通义千问** - DashScope API
- **Ollama** - 本地 LLM 运行时

---

## 📂 项目结构

```
WiseTrans_open/
├── backend/                    # 后端代码
│   ├── api/                   # FastAPI 应用
│   │   ├── main.py           # 主应用和路由
│   │   └── schemas.py        # API 数据模型
│   ├── config/               # 配置管理
│   ├── core/                 # 核心业务逻辑
│   │   ├── extractor.py     # 术语提取器
│   │   ├── translator.py    # 术语翻译器
│   │   └── book_translator.py # 书籍翻译器
│   ├── models/              # 数据模型
│   ├── services/            # 业务服务
│   └── utils/               # 工具函数
├── frontend/                # 前端代码
│   ├── src/
│   │   ├── views/          # 页面组件
│   │   ├── api/            # API 调用
│   ├── index.html
│   └── package.json
├── cli/                    # 命令行工具
│   ├── translate_complete.py  # 完整翻译流程
│   ├── translate_terms.py     # 术语翻译
│   └── translate_book.py      # 书籍翻译
├── scripts/               # 脚本工具
│   ├── start.sh          # 启动脚本
│   └── stop.sh           # 停止脚本
├── data/                 # 书籍数据（向量库、缓存）
├── uploads/              # 上传文件
├── outputs/              # 输出文件
├── config.json           # 配置文件
├── requirements.txt      # Python 依赖
└── README.md            # 本文件
```

---

## 🎯 核心功能详解

### 1. RAG 增强翻译

**什么是 RAG？**
- RAG（Retrieval-Augmented Generation）是一种结合检索和生成的 AI 技术
- 在翻译时从术语库中检索相关术语，确保翻译一致性

**混合检索策略**
```python
# 关键词匹配 - 精确匹配文本中出现的术语
keyword_matches = search_by_keywords(text, glossary)

# 向量检索 - 语义相似度检索相关术语
vector_matches = search_by_similarity(text, vector_db)

# 合并结果 - 去重后提供给 LLM
final_context = merge_and_deduplicate(keyword_matches, vector_matches)
```

**优势**
- ✅ 术语翻译一致性高
- ✅ 自动发现相关概念
- ✅ 减少人工校对工作

### 2. 上下文感知翻译

**章节摘要生成**
- 每章翻译完成后自动生成 200-300 字摘要
- 包含关键情节、人物、场景信息

**累积上下文维护**
- 维护从开始到当前章节的故事概要
- 使用 LLM 智能整合，保持连贯性

**翻译时的上下文注入**
```
翻译提示词结构：
┌──────────────────────────┐
│ 系统角色（专业翻译）      │
├──────────────────────────┤
│ 故事发展概要（累积）      │
├──────────────────────────┤
│ 上一章内容简介            │
├──────────────────────────┤
│ 术语表参考（RAG 检索）    │
├──────────────────────────┤
│ 待翻译文本                │
├──────────────────────────┤
│ 翻译要求和约束            │
└──────────────────────────┘
```

**效果**
- ✅ 更准确理解代词指代
- ✅ 保持故事连贯性
- ✅ 符合上下文的表达方式

### 3. 进度管理与缓存

**进度跟踪**
```json
{
  "translated_chapters": ["chapter_0", "chapter_1", "chapter_2"],
  "last_chapter": "Chapter III",
  "total_chapters": 24,
  "failed_chapters": []
}
```

**多层缓存机制**
- 章节翻译缓存：避免重复翻译
- 术语向量缓存：加速检索
- 章节摘要缓存：无需重复生成

**断点续传**
- 自动检测已完成的章节
- 从上次中断处继续翻译
- 支持手动选择章节范围

---

## ⚙️ 配置说明

### config.json 配置文件

```json
{
  "api_key": "your-api-key-here",              // LLM API 密钥
  "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",  // API 端点
  "llm_model": "qwen-flash",                   // LLM 模型名称
  "embedding_model": "text-embedding-v4",      // 向量化模型
  "target_language": "中文",                    // 目标语言
  "batch_size": 20,                            // 批量翻译大小
  "temperature": 0.3,                          // LLM 温度参数
  "rag_top_k": 10,                            // RAG 检索 top-k
  "chroma_dir": "./chroma_db",                // 向量数据库目录
  "data_dir": "./data"                        // 书籍数据目录
}
```


### 支持的 LLM 提供商（指经过测试）

| 提供商 | 模型示例 | 配置方法 |
|--------|---------|----------|
| OpenAI | gpt-4o-mini, gpt-4 | 设置 api_key 和 base_url |
| 阿里云通义千问 | qwen-flash, qwen-plus | 使用 DashScope API |
| Ollama | qwen3:0.6b, llama3 | base_url=http://localhost:11434/v1 |
| 其他兼容 OpenAI API 的服务 | - | 设置对应的 base_url |

---

## 💰 成本估算

### 使用云服务（以 300 页小说为例）

#### OpenAI GPT-4o-mini
- 术语提取：免费（本地 spaCy）
- 术语翻译（500 个术语）：~$0.15
- 书籍翻译（100k 单词）：~$2-3
- **总计：约 $2.5-3.5**

#### 阿里云通义千问 Qwen-Flash
- 术语翻译：~¥0.5
- 书籍翻译：~¥5-8
- **总计：约 ¥5.5-8.5**

### 使用本地模型（Ollama）

**完全免费！** 🎉

但需要：
- 足够的硬件资源（建议 16GB+ RAM）
- 下载模型文件（通常几 GB）
- 翻译速度较慢

---

## 🤝 贡献指南

我们欢迎所有形式的贡献！

### 如何贡献

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 贡献方向

- 🐛 报告和修复 Bug
- ✨ 提出新功能建议
- 📝 改进文档
- 🌍 添加多语言支持
- 🎨 优化 UI/UX
- ⚡ 性能优化


### 灵感来源

我恨垃圾翻译
