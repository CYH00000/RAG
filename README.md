# RAG 智能问答系统

基于 Flask + ChromaDB 的 RAG (Retrieval-Augmented Generation) 智能问答系统。上传文档后，系统自动进行文本分割、向量化存储，提问时检索相关片段并生成增强回答。

## 功能特性

- **文档管理**：支持上传 TXT / PDF / DOCX 文档，自动分割与向量化
- **多向量模型**：可选择通义千问 (DashScope) 或火山引擎 (Ark) 作为 Embedding 模型
- **LLM 对话**：使用 DeepSeek v4-pro 模型生成回答
- **来源追溯**：回答附带原文引用，可追溯到具体文档和片段
- **中文界面**：全中文 Web 操作界面
- **安全设计**：API Key 仅存储在浏览器加密 Session 中，不落盘

## 技术栈

| 层级 | 技术 |
|------|------|
| Web 框架 | Flask 3.x |
| 向量存储 | ChromaDB (本地持久化) |
| LLM | DeepSeek v4-pro |
| 向量模型 | 通义千问 text-embedding-v3 / 火山引擎 doubao-embedding-vision |
| 文档解析 | pypdf (PDF) / python-docx (DOCX) |
| 前端 | 原生 HTML/CSS/JS，无框架依赖 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动服务

```bash
python app.py
```

### 3. 打开浏览器

访问 **http://127.0.0.1:5000**

### 4. 使用流程

1. 填写 **DeepSeek API Key** 和 **向量模型 API Key**
2. 选择向量模型提供商（通义千问 / 火山引擎）
3. 点击「保存配置」，系统会自动验证 API Key
4. 上传文档（支持 .txt / .pdf / .docx）
5. 在聊天框输入问题，获取基于文档的回答

## API 文档

| Method | Route | Description |
|--------|-------|-------------|
| POST | `/api/configure` | 配置 API Key 和向量模型 |
| GET | `/api/config-status` | 查询配置状态 |
| POST | `/api/upload` | 上传文档并向量化存储 |
| GET | `/api/documents` | 列出已上传的文档 |
| DELETE | `/api/documents/<id>` | 删除文档及其向量数据 |
| POST | `/api/query` | 提交问题，获取 RAG 增强回答 |

## 项目结构

```
RAG/
├── app.py                    # Flask 入口，API 路由
├── requirements.txt          # Python 依赖
├── rag/
│   ├── document.py           # TXT/PDF/DOCX 文档加载器
│   ├── splitter.py           # 递归字符分割器
│   ├── embeddings.py         # Embedding 模型封装（Qwen / 火山引擎）
│   ├── store.py              # ChromaDB 向量存储封装
│   ├── llm.py                # DeepSeek LLM 客户端
│   └── pipeline.py           # RAG 流水线编排（摄入 + 查询）
├── static/
│   ├── css/style.css         # 样式
│   └── js/main.js            # 前端交互逻辑
├── templates/
│   └── index.html            # 页面模板
├── uploads/                  # 临时上传目录
└── chroma_db/                # ChromaDB 持久化存储
```

## 环境变量

复制 `.env.example` 为 `.env`，可选配置：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `FLASK_SECRET_KEY` | Flask Session 加密密钥 | 自动生成随机密钥 |

## License

MIT
