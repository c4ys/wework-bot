# ADR-0001: 双路径消息路由架构

- **日期**: 2025-07-15
- **状态**: accepted

---

## 背景

wework-bot 需要处理两类用户请求：

1. **FAQ 查询** — 典型的知识库问答（"怎么退货？""运费多少？"），期望返回预设的标准答案
2. **工具查询** — 需要查询外部系统的实时数据（"我的订单到哪了？""账户余额多少？"），需要调用外部 API

系统需要同时支持这两类请求，且允许用户选择是否引入 LLM。

---

## 方案对比

### 方案 A：纯向量检索直接返回（无 LLM）

所有消息 → 向量检索 → 直接返回匹配度最高的知识条目原文

- **优点**：零 LLM 成本、低延迟、回答可预测、无幻觉
- **缺点**：无法处理工具调用意图（"查我的订单"）；无法对答案做上下文润色

### 方案 B：统一 LLM 路径

所有消息 → LLM 处理（或 RAG + LLM 生成，或 LLM + function calling）

- **优点**：灵活，可以覆盖所有消息类型
- **缺点**：每一条消息都产生 LLM 成本；延迟增加；LLM 幻觉风险；LLM 配置变为强依赖

### 方案 C：双路径（FaqPipeline + ToolPipeline）

先走向量检索 → 命中高置信度 FAQ 则直接返回；未命中或识别工具意图 → 走 LLM + function calling

- **优点**：FAQ 零成本低延迟；tool 场景用 LLM 的灵活性；LLM 是可选的降级能力
- **缺点**：两条 pipeline 需要维护；路由决策点需要精心设计

---

## 决策

**选择方案 C（双路径架构）。**

实现细节：

- **FaqPipeline** 始终启用。向量检索（pgvector）后，置信度 ≥ 阈值则返回原文，< 阈值则标记为未命中。
- **ToolPipeline** 仅在配置了 LLM API 时启用。收到 `kf_msg_or_event` 后，若 FaqPipeline 未命中，且有可用 MCP Tool，则进入 LLM + function calling 流程。
- **Router** 决策顺序：FaqPipeline 优先 → 高置信度命中则直接返回 → 未命中 + LLM 已配置 + MCP Tool 可用 → ToolPipeline → 都无法处理 → 转人工判定。

LLM 是可选的：未配置时，系统降级为纯 FaqPipeline + 转人工。

---

## 后果

### 正面
- FAQ 场景保持零 LLM 成本和低延迟
- 用户可按需引入 LLM，渐进式升级
- ToolPipeline 的引入不影响已有 FaqPipeline 行为

### 负面
- 两条 pipeline 增加代码复杂度
- Router 的决策逻辑需要覆盖边界情况（如 FAQ 匹到了但置信度中等——算是命中还是未命中？）
- 如果未来 ToolPipeline 的使用频率远超 FaqPipeline，方案 B 可能更简洁

### 迁移路径
- 若未来决定全切方案 B：删除 FaqPipeline 和 Router，将向量召回结果作为 LLM prompt context 即可
- 若需要更精细的意图分类：Router 可扩展为独立的意图分类器（在 FaqPipeline 之前做预分类）
