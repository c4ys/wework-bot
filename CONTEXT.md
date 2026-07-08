# CONTEXT — wework-bot

> 领域术语表（Ubiquitous Language）。不含实现细节，只定义「是什么」和「怎么叫」。
> 当你在代码、文档、UI 中使用以下任一术语时，请严格使用此定义。

---

## 核心领域

### Customer（客户）
通过微信触点（公众号、小程序、视频号等）发起咨询的外部用户。由企业微信以 `external_userid` 标识。

### Servicer（接待人员 / 客服）
企业内部负责接待客户咨询的人员。在企业微信客户端内工作，通过企微原生界面接收和回复消息。

### KfAccount（客服账号）
企业微信「微信客服」功能中的客服账号，以 `open_kfid` 标识。一个企业可以有多个客服账号，对应不同的业务场景或入口。本系统中通常指代一个已接入的客服账号。

---

## 会话与消息

### Session（会话）
一个 Customer 与系统（或 Servicer）之间的一次持续对话。Session 从客户进入客服入口开始，到会话结束（主动关闭或超时）为止。Session 保留历史消息上下文，用于提升检索质量。

- Session 有三个阶段：**AI 接待** → **转人工** → **人工接待**（可选）
- Session 的生命周期事件包括：创建、消息收发、转人工、结束

### Message（消息）
Session 中的一条消息。可能是 Customer 发出的文本/图片/语音等，也可能是系统发出的回复。

- 消息来源（origin）：`customer`（客户发送）、`servicer`（接待人员发送）、`system`（系统事件）
- 消息类型包括：text、image、voice、video、file、location、link、business_card、miniprogram、msgmenu、event

### Transfer（转人工）
将当前 Session 的控制权从 AI 移交给人工 Servicer 的操作。

- 触发方式：客户主动请求（如点击「转人工」菜单）、AI 自动判定（匹配置信度低于阈值）
- 转人工后，后续消息不再经过 AI pipeline，由 Servicer 直接接待

---

## 知识库

### KnowledgeEntry（知识条目）
知识库中的一条 FAQ 记录。包含标题、内容文本、向量 embedding。一条 KnowledgeEntry 对应一个「问题→答案」对。

- 状态：`active`（生效中）、`inactive`（已停用）
- 每一次被匹配命中，hit_count +1

### KnowledgeGroup（知识分组）
知识条目的分类容器。MVP 阶段不实现，但数据模型预留 `group_id` 字段用于未来扩展。分组可嵌套。

### Embedding
将 KnowledgeEntry 的文本内容或 Customer 的提问文本转换为固定维度的向量。用于语义相似度检索。Embedding 由外部 API（OpenAI 兼容接口）生成。

### MatchResult（匹配结果）
一次向量检索返回的结果集。包含按相似度排序的 Top-K 条 KnowledgeEntry，每个带有置信度分数（cosine similarity）。

- 置信度 ≥ 阈值 → 命中，直接返回对应答案
- 置信度 < 阈值 → 未命中，触发转人工判定

---

## AI 管道

### Pipeline（消息处理管道）
处理一条 Customer Message 的完整流程。系统中有两条管道：

- **FaqPipeline**：向量检索 → 置信度判定 → 直接返回知识条目原文 / 转人工
- **ToolPipeline**：LLM 意图理解 → 选择 MCP Tool → 调用外部工具 → LLM 生成回复

### Router（消息路由器）
决定一条 Message 走 FaqPipeline 还是 ToolPipeline 的决策点。

- 优先走 FaqPipeline：先做向量检索，若命中高置信度条目则直接返回
- 若未命中或识别出工具调用意图 → 走 ToolPipeline

### LLM
大语言模型，通过 OpenAI 兼容 API 接入。在 ToolPipeline 中承担两个角色：
1. 理解用户意图并选择合适的 MCP Tool（function calling）
2. 基于 Tool 返回结果生成自然语言回复

- LLM 配置是**可选的**：未配置时 ToolPipeline 不可用，仅 FaqPipeline 运行
- LLM 和 Embedding 分开配置（可使用不同的 API endpoint 和 key）

---

## MCP

### McpServer（MCP 服务器）
一个外部 MCP 协议的服务器连接配置。包含传输方式（stdio / HTTP）、连接参数（command + args 或 URL）、环境变量等。系统作为 MCP Client 连接它。

### McpTool（MCP 工具）
McpServer 暴露的一个可调用工具（tool）。在 ToolPipeline 中由 LLM 通过 function calling 选择并调用。

---

## 统计

### HitRanking（命中排行）
按 KnowledgeEntry.hit_count 降序排列，展示最常被匹配到的知识条目。

### TransferRate（转人工率）
`转人工次数 / 总会话数`，衡量 AI 独立解决能力的核心指标。

### StatsSnapshot（统计快照）
一组基础运营指标：总消息数、AI 回复数、转人工次数、转人工率、知识条目命中排行。以日为粒度聚合。

---

## 企微集成

### CallbackEvent（回调事件）
企业微信服务器主动 POST 到本系统的 HTTP 请求。MsgType 固定为 `event`，Event 固定为 `kf_msg_or_event`。不包含消息内容，仅携带 `Token` 和 `OpenKfId`。

### SyncMsg（消息同步）
本系统调用企微 `sync_msg` API，以游标（cursor）分页拉取自上次同步以来的新消息。一次 SyncMsg 可能拉回多条 Message。

### MessageQueue（消息队列）
基于 Redis 的轻量任务队列。CallbackEvent 到达后，将 `{token, open_kfid}` 入队即返回 200，由后台 Worker 异步消费并执行 SyncMsg。

---

## 技术边界

| 组件 | 用途 |
|------|------|
| PostgreSQL + pgvector | 业务数据存储 + 向量检索 |
| Redis | 消息队列 + 回调消峰 |
| Python FastAPI | 后端服务（回调接收 + Admin API） |
| Vue 3 | Web 管理后台 |
| OpenAI 兼容 API | Embedding 生成 + LLM 调用（均为可选配置） |
| Docker Compose | 一键部署 |
