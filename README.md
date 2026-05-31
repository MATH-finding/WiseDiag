# 慧诊 (WiseDiag) - 基层医疗智能辅助问诊系统

<div align="center">

**面向基层医疗场景的智能辅助问诊、分诊与医生决策支持平台**

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![React](https://img.shields.io/badge/React-19.2.4-61dafb.svg)](https://reactjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.116.0-009688.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg)](https://www.postgresql.org/)

[在线演示](http://124.223.29.90) | [技术文档](#技术架构) | [快速开始](#快速开始)

</div>

---

## 📋 项目简介

慧诊是一个专为基层医疗机构设计的智能辅助问诊系统，通过 AI 技术辅助医生进行问诊、分诊和临床决策，提升基层医疗服务质量和效率。

### 核心特性

- 🤖 **智能问诊** - AI 驱动的结构化问诊流程，自动生成诊断建议
- 📚 **知识库检索** - 基于 RAG 的医学知识库，实时检索权威医学资料
- 🔍 **智能追问** - 根据患者症状智能生成追问问题，完善病史采集
- ⚠️ **风险预警** - 实时识别高危症状，优先处理紧急病例
- 📊 **知识图谱** - 可视化展示疾病、症状、药物之间的关联关系
- 👨‍⚕️ **医生审核** - 完整的医生复核流程，确保诊断准确性
- 📄 **报告导出** - 自动生成问诊报告 PDF，支持在线预览和下载

---

## 🏗️ 技术架构

### 前端技术栈

- **框架**: React 19.2.4 + TypeScript 6.0.2
- **构建工具**: Vite 8.0.4
- **路由**: React Router 7.14.0
- **样式**: 原生 CSS（无 UI 框架依赖）
- **特点**: 轻量级、高性能、无第三方 UI 组件库

### 后端技术栈

- **框架**: Python 3.11 + FastAPI 0.116.0
- **数据库**: PostgreSQL 16 + pgvector (向量检索)
- **缓存**: Redis 7
- **ORM**: SQLAlchemy 2.0.41 + Alembic (数据库迁移)
- **AI 能力**:
  - DeepSeek-V3 (大语言模型)
  - Sentence Transformers (本地 Embedding)
  - paraphrase-multilingual-MiniLM-L12-v2 (多语言向量模型)

### 部署架构

- **容器化**: Docker Compose 4 容器架构
  - `huizhen-nginx`: Nginx + 前端静态文件
  - `huizhen-backend`: FastAPI 后端服务
  - `huizhen-postgres`: PostgreSQL 16 + pgvector
  - `huizhen-redis`: Redis 7
- **生产环境**: 腾讯云 Ubuntu
- **访问地址**: http://124.223.29.90

---

## 🚀 快速开始

### 前置要求

- Docker & Docker Compose
- Node.js 18+ (本地开发)
- Python 3.11+ (本地开发)

### 使用 Docker Compose 部署（推荐）

```bash
# 1. 克隆仓库
git clone https://github.com/MATH-finding/HuiZhen.git
cd HuiZhen

# 2. 配置环境变量
cd infra
cp .env.example .env
# 编辑 .env 文件，填写必要的配置（数据库密码、API Key 等）

# 3. 启动所有服务
docker compose up -d --build

# 4. 查看服务状态
docker compose ps

# 5. 查看日志
docker compose logs -f backend
```

访问 http://localhost 即可使用系统。

### 本地开发

#### 前端开发

```bash
cd frontend
npm install
npm run dev  # 访问 http://localhost:5173
```

#### 后端开发

```bash
cd backend
pip install -e .
uvicorn app.main:app --reload  # 访问 http://localhost:8000
```

---

## 📁 项目结构

```
HuiZhen/
├── frontend/              # 前端代码
│   ├── src/
│   │   ├── features/     # 功能模块（问诊、患者、RAG 等）
│   │   ├── app/          # 应用核心（路由、布局）
│   │   └── shared/       # 共享组件和工具
│   ├── Dockerfile
│   └── package.json
├── backend/               # 后端代码
│   ├── app/
│   │   ├── api/          # API 路由和 Schema
│   │   ├── modules/      # 业务模块
│   │   ├── db/           # 数据库配置
│   │   └── main.py       # 应用入口
│   ├── alembic/          # 数据库迁移
│   ├── models/           # AI 模型文件
│   ├── Dockerfile
│   └── pyproject.toml
├── infra/                 # 部署配置
│   ├── docker-compose.yml
│   ├── nginx/            # Nginx 配置
│   └── postgres/         # PostgreSQL 初始化脚本
└── README.md
```

---

## 🎯 核心功能

### 1. 智能问诊

- 结构化采集患者主诉、现病史、既往史、生命体征
- AI 自动分析症状，生成疑似疾病和诊断建议
- 实时风险评估，高危症状红牌预警

### 2. RAG 知识库

- 支持 PDF 医学文档上传和向量化
- pgvector 向量检索，毫秒级响应
- DeepSeek-V3 生成 grounded answer，引用来源标注

### 3. 知识图谱

- 可视化展示疾病、症状、药物、检查项之间的关联
- 支持节点拖拽、缩放、筛选
- 多维度关系权重系统

### 4. 医生审核

- 三类队列：待复核、需补充、已复核
- 医生留痕与时间戳记录
- 问诊报告 PDF 导出

### 5. 患者档案

- 患者 CRUD 管理
- 问诊时间轴展示
- 历史快照复盘

---

## 🔒 安全特性

- **认证**: JWT access token + refresh token
- **密码加密**: Argon2 算法
- **权限控制**: RBAC 权限体系（admin/doctor）
- **限流保护**: SlowAPI + Redis 分布式限流
- **审计日志**: 敏感操作全记录
- **医疗安全**: 高危症状优先识别，"仅供辅助参考"免责声明

---

## 📊 数据库设计

### 核心表结构

- `users` - 用户账号（JWT 认证 + RBAC 权限）
- `patients` - 患者档案（基本信息 + 慢病标签 + 历史记录）
- `consultations` - 问诊记录（AI 分析 + 医生审核 + PDF 导出）
- `knowledge_documents` - 知识库文档（PDF 存储 + 元数据管理）
- `knowledge_chunks` - 向量化片段（pgvector 检索）
- `audit_logs` - 审计日志（敏感操作全记录）

---

## 🛠️ 开发指南

### API 文档

启动后端服务后，访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 数据库迁移

```bash
cd backend
# 创建新迁移
alembic revision --autogenerate -m "描述"
# 执行迁移
alembic upgrade head
```

### 环境变量配置

关键环境变量（在 `infra/.env` 中配置）：

```bash
# 数据库
DATABASE_URL=postgresql+psycopg://postgres:password@postgres:5432/huizhen_ai

# Redis
REDIS_URL=redis://redis:6379/0

# LLM
LLM_ENABLED=true
LLM_PROVIDER=deepseek
LLM_API_KEY=sk-your-api-key
LLM_BASE_URL=https://api.deepseek.com

# JWT
JWT_SECRET_KEY=your-secret-key-at-least-32-bytes

# 种子数据控制（生产环境应设为 false）
PATIENTS_SEED_ON_STARTUP=false
KNOWLEDGE_SEED_ON_STARTUP=false
AUTH_SEED_ON_STARTUP=false
```

---

## 📝 注意事项

### 医疗安全边界

⚠️ **重要声明**：

- 本系统是**辅助系统**，不是自动诊断系统
- 不替代执业医生判断
- 不提供自主处方决策
- 高危症状优先进入预警/转诊链路
- 所有输出必须体现"仅供辅助参考"的语义

### 模型文件下载

由于 GitHub 文件大小限制，Embedding 模型文件（`model.safetensors`，449MB）未包含在仓库中。

请从 Hugging Face 下载：
```bash
cd backend/models/paraphrase-multilingual-MiniLM-L12-v2
wget https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/model.safetensors
```

或使用 Hugging Face CLI：
```bash
pip install huggingface-hub
huggingface-cli download sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --local-dir backend/models/paraphrase-multilingual-MiniLM-L12-v2
```

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 👥 作者

**MATH-finding** - [GitHub](https://github.com/MATH-finding)

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [React](https://reactjs.org/) - 用户界面构建库
- [PostgreSQL](https://www.postgresql.org/) - 强大的开源数据库
- [pgvector](https://github.com/pgvector/pgvector) - PostgreSQL 向量扩展
- [DeepSeek](https://www.deepseek.com/) - 大语言模型 API
- [Sentence Transformers](https://www.sbert.net/) - 文本向量化库

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给个 Star！⭐**

Made with ❤️ by MATH-finding

</div>
