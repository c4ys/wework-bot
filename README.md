# wework-bot

> 基于企业微信「微信客服」API 的开源 AI 客服系统。

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**wework-bot** 接入企业微信「微信客服」渠道，客户从微信公众号、小程序、视频号等入口发起咨询，系统通过向量检索自动匹配知识库返回答案，回答不了时智能转人工。支持 MCP 工具调用（查订单、查余额等外部系统查询），以及基础运营数据统计。

---

## 功能

| 模块 | 说明 |
|------|------|
| 🤖 **AI 自动应答** | 向量语义检索匹配知识库条目，直接返回预设答案 |
| 🔧 **MCP 工具调用** | 对接外部 MCP Server，LLM 自动选择工具查询实时数据 |
| 👤 **转人工** | AI 无法回答时自动转接，客服在企业微信客户端内接待 |
| 📚 **知识库管理** | Web 后台管理 FAQ，支持启用/停用、命中统计（分组功能规划中） |
| 📊 **数据统计** | 总消息数、AI 回复数、转人工率、知识条目命中排行 |
| 🔥 **热门问题** | 按命中次数排行，发现高频问题 |
| 🔌 **LLM 可选** | 不配 LLM 也能跑纯 FAQ 模式；配置后自动激活 MCP 工具调用能力 |

---

## 架构

```
客户(微信) → 企微服务器 → 回调(仅事件通知)
                              │
                              ▼
┌─────────────────────────────────────────────┐
│                 wework-bot                   │
│                                              │
│  ① 回调入队(Redis) → ② Worker sync_msg 拉取 │
│         │                                    │
│         ▼                                    │
│  ③ MessageRouter 路由                        │
│         │                                    │
│    ┌────┴────┐                               │
│    ▼         ▼                               │
│ FaqPipeline  ToolPipeline                    │
│ (向量检索)   (LLM+MCP)                       │
│    │         │                               │
│    └────┬────┘                               │
│         ▼                                    │
│  ④ send_msg 回复 / 转人工                    │
└─────────────────────────────────────────────┘
```

详细架构决策见 [`docs/adr/0001-dual-path-message-routing.md`](docs/adr/0001-dual-path-message-routing.md)，领域术语表见 [`CONTEXT.md`](CONTEXT.md)。

---

## 快速开始

### 前置条件

- Docker & Docker Compose
- 企业微信「微信客服」账号（需配置回调 URL）
- （可选）OpenAI 兼容 API key（用于 Embedding 和 LLM）

### 1. 克隆并配置

```bash
git clone <repo-url> && cd wework-bot
cp .env.example .env
# 编辑 .env，填入企业微信和 API 配置
```

### 2. 启动

```bash
docker-compose up -d
```

服务启动后：
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

### 3. 初始化数据库

```bash
# 运行 Piccolo 迁移（创建表）
docker-compose exec app piccolo migrations forwards all

# 创建管理员账号
docker-compose exec app piccolo user create
```

### 4. 配置企业微信回调

在企业微信管理后台 → 微信客服 → 开发配置中，将回调 URL 指向：

```
https://<你的域名>/api/wecom/callback
```

---

## 配置项

完整配置见 `.env.example`，核心项：

| 变量 | 说明 |
|------|------|
| `WECOM_CORP_ID` | 企业微信 CorpID |
| `WECOM_SECRET` | 企业微信应用 Secret |
| `WECOM_TOKEN` | 回调验证 Token |
| `WECOM_ENCODING_AES_KEY` | 回调消息加解密 AES Key |
| `EMBEDDING_API_BASE` | Embedding API 地址（OpenAI 兼容） |
| `EMBEDDING_API_KEY` | Embedding API Key |
| `LLM_API_BASE` | LLM API 地址（可选，不配则纯 FAQ 模式） |
| `LLM_API_KEY` | LLM API Key（可选） |

---

## 技术栈

| 组件 | 选型 |
|------|------|
| 后端框架 | Python 3.13 + FastAPI |
| ORM | Piccolo (async) |
| 数据库 | PostgreSQL + pgvector |
| 缓存/队列 | Redis |
| 向量化 | OpenAI 兼容 Embedding API |
| LLM | OpenAI 兼容 Chat Completion API |
| 前端 | Vue 3（规划中） |
| 部署 | Docker Compose |

---

## 项目结构

```
wework-bot/
├── app/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置管理 (Pydantic Settings)
│   ├── piccolo_app.py       # Piccolo app 注册
│   ├── tables/              # 数据表定义
│   │   ├── knowledge.py     #   KnowledgeGroup, KnowledgeEntry
│   │   ├── session.py       #   Session, Message
│   │   └── mcp.py           #   McpServer
│   ├── routes/              # API 路由
│   │   ├── auth.py          #   POST /api/auth/login
│   │   ├── knowledge.py     #   CRUD /api/knowledge/entries
│   │   ├── session.py       #   GET  /api/sessions
│   │   ├── mcp.py           #   CRUD /api/mcp/servers
│   │   ├── stats.py         #   GET  /api/stats/*
│   │   └── wecom.py         #   GET+POST /api/wecom/callback
│   └── services/            # 业务逻辑
│       ├── embedding.py     #   Embedding 生成
│       ├── wecom.py         #   企微 API 客户端
│       ├── pipeline.py      #   消息路由管道
│       └── mcp_client.py    #   MCP 客户端
├── CONTEXT.md               # 领域术语表
├── docs/adr/                # 架构决策记录
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── piccolo_conf.py
└── .env.example
```

---

## 开发

```bash
# 安装依赖
pip install -e ".[dev]"

# 启动开发服务器
uvicorn app.main:app --reload

# 运行迁移
piccolo migrations forwards all

# 创建新迁移
piccolo migrations new app --auto
```

---

## License

MIT
