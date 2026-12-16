---
author: ai
ai_editable: true
summary: '通过 SDK 上报追踪数据，并逐字段讲清 Observation 的 10 种 type、name/id/时间/环境/状态/成本，以及导出、Ask AI 与评论。'
refs:
  pages: []
  raw:
    - path: raw/langfuse/03. 数据上报.md
      sha256: dad7f77294f1b8afc8c6fe66bd19adea3dad2c232a185746506ab127caf7d5db
    - path: raw/langfuse/04. Observation.md
      sha256: 0266b89232f44bb0c99ec2818d884cff5363891f7fa264180ec57e2badddfa13
updated_by: ai
updated: 2026-12-16
---

我们极少直接发 HTTP 请求给 Langfuse，绝大多数时候是通过 SDK，在 Agent 运行过程中自动上报数据。上报进来的每一条记录就是一个 Observation，理解它的字段，等于理解了后面所有筛选、统计和评估的基础。

## 1. 本地环境与 SDK 安装

```shell
uv add langfuse
```

学习阶段建议直接用 `uv sync`，保持版本统一。

如果项目同时接了 LangSmith，可以在 `.env` 里关掉它的追踪，避免两边重复上报：

```shell
LANGSMITH_TRACING=false
```

## 2. 核心概念：User → Session → Trace → Observation

![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255212_langfuse-user-session-trace-observation.png)

用一次客服对话来类比：

- **User ID**：是谁在对话，用来把同一个人跨多次的请求串起来。
- **Session ID**：哪一段连续对话，比如用户今天下午的这一轮会话。
- **Trace**：一次完整的请求/运行，从用户发话到 Agent 给出最终答复。
- **Observation**：这次运行里的每一个步骤，比如一次模型调用、一次工具执行、一次检索。

所以层级是「一个 User 有多个 Session，一个 Session 有多个 Trace，一个 Trace 有多个 Observation」。根 Observation 通常代表整个 Trace，并把 User ID 和 Session ID 挂在它上面。

## 3. 在控制面里筛选

在控制面里，可以直接按 Observation 的属性筛选行。常用的筛选维度就是下面这些字段：type、name、environment、status、time、cost。

## 4. type：Observation 的十种身份

每个 Observation 带一个 `type` 字段，它负责两件事：

1. 用于筛选、统计和评估。
2. 告诉控制面应该如何展示和解释这条记录。

**自动上报的五种**（接好 LangChain/LangGraph 埋点后不用管）：

| 类型         | 图示                                                                                            | 含义                                             | 自动上报规则                                                       |
| ------------ | ----------------------------------------------------------------------------------------------- | ------------------------------------------------ | ------------------------------------------------------------------ |
| `agent`      | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255215_agent.svg)      | 负责决策应用流程，并在大模型指导下编排工具等步骤 | `graph_id` 包含 `agent` 时自动上报                                 |
| `chain`      | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255215_chain.svg)      | 连接不同应用步骤                                 | `graph_id` 不包含 `agent` 时，以及其他未知步骤，会被识别为 `chain` |
| `generation` | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255216_generation.svg) | 一次大模型生成                                   | 调用 Chat Model 或 LLM 时自动上报                                  |
| `tool`       | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255217_tool.svg)       | 执行工具                                         | LangChain Tool 被实际执行时自动上报                                |
| `retriever`  | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255217_retriever.svg)  | 从向量库、数据库或其他知识源中执行只读检索       | 调用 LangChain Retriever 时自动上报                                |

**需要手动标记的五种**：

| 类型        | 图示                                                                                           | 含义                                               | 为什么要手动                                      |
| ----------- | ---------------------------------------------------------------------------------------------- | -------------------------------------------------- | ------------------------------------------------- |
| `event`     | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255218_event.svg)     | 记录 Trace 中某个时间点发生的离散事件              | 不会自动上报，需通过 SDK 单独记录                 |
| `span`      | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255218_span.svg)      | 一段通用的、有开始和结束时间的工作                 | 不会自动上报，手动上报时自行标记为 `span`         |
| `evaluator` | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255219_evaluator.svg) | 评估大模型输出的相关性、正确性或有用性             | LangChain 评估链通常仍上报为 `chain`，需手动标记  |
| `embedding` | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255219_embedding.svg) | 调用模型生成向量，可记录模型、Token 用量和费用     | LangChain Embeddings 也需要手动标记为 `embedding` |
| `guardrail` | ![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388255219_guardrail.svg) | 检查并拦截恶意内容、越狱攻击或不符合规则的输入输出 | 不会自动上报，需通过 SDK 手动标记                 |

判断某个步骤该用哪种 type，看它在流程里「干什么」即可：做决策是 `agent`，串步骤是 `chain`，调模型是 `generation`，调工具是 `tool`，查知识库是 `retriever`，做质检是 `evaluator`，做向量化是 `embedding`，做安全拦截是 `guardrail`。

## 5. Name 与 Trace Name

自动上报时，Observation 的 `name` 来自 Runnable 的 `name` 值：

- Tool：工具名称，例如 `search_web`
- Model：模型类名，例如 `ChatOpenAI`
- LangGraph 节点：通常是节点名称
- Chain / Agent：`graph_id` 的名称

另外还有一个 **Trace Name**。通常做法是用根 Observation 代表一个 Trace，把它的 `Trace Name` 设置成 `Name` 的值，其他 Observation 留空。这样在看板里一眼就能看出某个 Trace 是「哪类任务」。

## 6. ID 与时间

- 每个 Observation 都归属于一个 `Trace ID`。
- 根 Observation 通常还会被挂上一个 `User ID` 和一个 `Session ID`。
- `Start Time` 是起始时间，`Latency` 是总耗时。

这两个字段是算「用户等了多久」「哪个步骤最慢」的原料，也是 [[【实战】告警]] 里延迟类告警的数据来源。

## 7. Environment

自动上报时，会读取环境变量 `LANGFUSE_TRACING_ENVIRONMENT` 作为上报环境。

比如设置 `LANGFUSE_TRACING_ENVIRONMENT=development`，那么上报的 Observation 的 `Environment` 就是 `development`。把开发、预发、生产分开，告警才能只在生产环境触发。

## 8. Status

对应日志级别：

| Status    | 说明                         |
| --------- | ---------------------------- |
| `DEBUG`   | 自动上报通常不会产生此状态   |
| `DEFAULT` | 无错误的自动上报都使用此状态 |
| `WARNING` | 自动上报通常不会产生此状态   |
| `ERROR`   | 发生错误时使用此状态         |

`Status Message` 通常用来保存异常信息，是排查报错的第一现场。

## 9. Costs

`Cost` 用来评估大模型调用产生的成本，依赖模型配置。配置位置在控制面的 `settings/Model Definitions`：先把每个模型的单价填进去，Langfuse 才能根据 Token 用量算出这次调用花了多少钱。

## 10. 导出、Ask AI 与评论

- **导出**：可以把筛选出来的 Observation 导出供后续分析，依赖环境变量 `LANGFUSE_S3_BATCH_EXPORT_ENABLED=true`。
- **Ask AI**：不知道怎么筛选时，可以让 AI 帮忙生成筛选条件，依赖下面这组环境变量：

  ```yaml
  LANGFUSE_AI_PROVIDER=
  LANGFUSE_AI_MODEL=
  LANGFUSE_AI_API_KEY=
  LANGFUSE_AI_BASE_URL=
  ```

- **Comment**：可以给每一条观测添加评论，之后还能按评论筛选。人工评估的结论就适合写在这里。
