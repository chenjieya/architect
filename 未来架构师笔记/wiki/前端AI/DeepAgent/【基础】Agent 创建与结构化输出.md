---
author: ai
ai_editable: true
summary: '用 create_agent 一行创建 Agent，并让模型按固定 JSON 格式回答：讲清参数表、场景、三条实现路线、ToolStrategy 内部机制与 Provider/Tool 策略选型。'
refs:
  pages:
    - 【导言】DeepAgent 生态与学习地图
    - 【基础】工具与工具节点
    - 【实战】Tool Calling
    - 【实战】封装 Tool Calling
  raw:
    - path: raw/langchain-python/02. 认识 Agent.md
      sha256: 2e4e0ebcbf7ad2fa9dd8366c54f36ca86dff3358328315d7131b7b5e3f4c3ab2
    - path: raw/langchain-python/03. 结构化输出.md
      sha256: 74ddfba2a98b8e037b7c78f3236ba07aa26c4bf7a49e1c3faf7d3f6a8a3bcf69
updated_by: ai
updated: 2026-12-19
---

`create_agent` 是进入这个生态的第一行代码。它把一个模型、一组工具、一套提示词"编译"成一张可以运行的图。理解它的参数，就等于先看清了整辆车的仪表盘。

## 1. 创建 Agent

最少只需要告诉它用哪个模型：

```python
agent = create_agent(
    model="anthropic:qwen3.7-plus",  # 必填：供应商:模型名
)
```

这里的写法是 `Provider:Model Name`，冒号前面是模型服务商，冒号后面是具体型号。换个服务商，只改这个字符串，后面的业务代码不用动——这就是 [[【导言】DeepAgent 生态与学习地图]] 里说的"统一模型外观"。

## 2. 选填参数

| 参数名           | 含义                                         | 默认值                   |
| ---------------- | -------------------------------------------- | ------------------------ |
| `tools`          | 工具列表                                     | 无工具                   |
| `system_prompt`  | 系统提示词                                   | 无系统提示词             |
| `state_schema`   | 图状态的数据结构                             | 只有一个 `messages` 字段 |
| `context_schema` | context 的结构                               | 无                       |
| `checkpointer`   | 检查点存储方案，使用 Agent Server 时无须传递 | 无检查点                 |
| `store`          | store 存储方案，使用 Agent Server 时无须传递 | 无 store                 |

用大白话拆一下容易困惑的三个：

- **`state_schema`**：图在运行时随身携带的"书包"。默认只装 `messages`（对话消息），需要记住别的字段时就自己定义。
- **`checkpointer`**：把书包每隔一段时间拍张照片存起来，服务重启后能接着聊。交给 Agent Server 托管时不用自己配。
- **`store`**：跨线程的长期记忆，相当于把东西存进仓库而不是随身书包，详见 [[【基础】Store 与长期记忆]]。

## 3. 结构化输出是什么

默认情况下，模型回一大段自由文本。但程序要的是能直接读的字段。结构化输出就是让 Agent **始终按一张固定的表格填空**：

```json
{
  "name": "张三",
  "phone": "13300001111",
  "address": "四川省成都市xxxx"
}
```

把模型想象成一个很会说话但不会填表的实习生：以前他说一段话你得自己听重点，现在给他一张带字段名的表，他只能往格子里写，程序拿过来就能直接用。

## 4. 常见场景

| 场景           | 输出示例                                                                               |
| -------------- | -------------------------------------------------------------------------------------- |
| 信息抽取       | `{"name": "张三", "phone": "13300001111", "address": "四川省成都市xxxx"}`              |
| 分类或打标签   | `{"category": "退款", "urgency": "高"}`                                                |
| 情感分析       | `{"sentiment": "负面", "score": 0.92, "reason": "用户对等待时间不满"}`                 |
| 生成数据库记录 | `{"customer_name": "李明", "phone": "138...", "appointment_time": "2026-08-21 14:00"}` |

共同点都是：**字段固定、类型固定、程序要直接消费**。

## 5. 三条实现路线

1. **工具调用**：强制模型调用一个参数就是目标格式的工具。思路和 [[【实战】Tool Calling]] 一致。
2. **模型服务商**：让服务商在接口层直接保证输出符合 `json_schema`，模型只能按 schema 生成。
3. **自动抉择**：LangChain 自己判断用哪一种。

## 6. ToolStrategy 内部机制

上面说"强制调用工具"，这里把内部过程拆开。一句话定位：**把你要的 JSON 格式伪装成一张工具参数表，强制模型调用它，再把工具参数当成最终答案。**

### 6.1 内部五步

以抽取姓名、电话、地址为例：

```python
class Person(BaseModel):
    name: str
    phone: str
    address: str

agent = create_agent(
    model="...",
    tools=[search_web],
    response_format=ToolStrategy(Person),
)
```

在图上要分清两条边。格式化工具**只被加进模型的工具清单**，并不注册进 `tools` 节点，所以它不走工具节点；解析和校验发生在 `model` 节点内部。

```mermaid
flowchart LR
  S["START"] --> M["model 模型节点"]
  M -->|"普通工具调用：Send 分发到 tools"| T["tools 节点：执行真实函数"]
  T -->|"ToolMessage 写回 messages"| M
  M -->|"格式化工具：节点内部校验通过"| E["END：structured_response"]
  M -->|"格式化工具：校验失败，注入错误 ToolMessage"| M
```

图里的自循环是 `model → model` 那条边，含义是"再调一次模型本身"；它和 `model → tools → model` 不是一回事。

- **情况一：调用普通工具节点**。模型输出 `tool_calls=[search_web(...)]`，条件边用 `Send` 把这个调用分发到 `tools` 节点；`tools` 真正执行函数，结果作为 `ToolMessage` 写回 `messages`，再回到 `model`。这是 `model ↔ tools` 的环。
- **情况二：调用格式化工具**。模型输出 `tool_calls=[Person(...)]`。这次调用**不会下发到 `tools` 节点**：`model` 节点在拿到模型返回后，就在节点内部把参数交给 Pydantic 校验。成功 → 写入 `structured_response` 并结束；失败 → 往 `messages` 里塞一条错误 `ToolMessage`，然后走 `model → model` 的边回到自己，让模型重填。

**为什么会有模型节点的自循环**：不是因为等工具节点的执行结果（那是 `model ↔ tools` 的环），而是因为格式化工具压根不下发——校验、成功判定、失败重试都在 `model` 节点内部完成。校验失败时消息里多了一条错误说明，必须再调一次模型才能让它据此重填，于是出现 `model → model`。如果整个 Agent 没有任何普通工具，图里就只有 `model` 一个节点，这条自循环就是唯一的回路。

1. **Schema 转参数表**：框架对 `Person` 调 `model_json_schema()`，得到字段、类型、必填项——正好就是工具调用的 `parameters`，和 [[【实战】封装 Tool Calling]] 里生成工具 schema 是同一回事。
2. **注册格式工具**：在给模型的工具清单里多加一个内部专用工具，参数就是上面那张表；它不进 `tools` 节点、没有真实函数体，所以永远不会被执行。
3. **强制调用**：请求模型时设置 `tool_choice="any"`，要求每一轮至少调用一个工具，不能只用纯文本糊弄过去；注意这不是只允许格式工具——普通工具照样能调，结束的那一次才调格式工具。
4. **循环照常跑**：模型该调 `search_web` 就调；准备好交付时，调用格式工具并填参数。
5. **节点内校验**：`model` 节点拿到返回后，在节点内部就用 Pydantic 校验格式工具的参数；通过则写进 state 的 `structured_response` 并结束，失败则注入错误 `ToolMessage` 并走 `model → model` 自循环重填（见上图）。程序拿到的是 `Person` 对象，直接 `.name`、`.phone`，不用解析文本。

### 6.2 和业务工具共存

两者都用 function calling 表达，但图上走法不同：

- 业务工具注册进 `tools` 节点，由它真正执行，负责干活取信息，可以调多次；
- 格式工具只加进模型工具清单、不进 `tools` 节点，校验在 `model` 节点内部完成，负责交付结果，通常只在最后调一次；
- 正因为复用同一通道，才避开了 ProviderStrategy 与工具调用互相打架的问题。
- 普通 Agent 在模型不再调用工具时就结束；ToolStrategy 用 `tool_choice="any"` 把这条路封住了，所以只能靠调用格式工具来结束。

### 6.3 优点与坑

- **优点**：不要求模型支持原生 `json_schema`，只要会 tool calling 就能用；字段有 Pydantic 校验；和工具共存无冲突。
- **坑**：模型可能在信息没收全时就过早调用格式工具，需要靠系统提示词约束"先查完再交付"；多一次工具调用往返，多花一点延迟和 token；模型必须支持 tool calling，且不同服务商对 `tool_choice` 的强制选项支持程度不同。
- **重试默认开着**：`handle_errors` 默认为 `True`，校验失败就把错误回喂模型重试，正是上图那条"失败回喂"的边；重试没有次数上限，只有 `recursion_limit` 兜底。默认错误模板可能带上出错的输入值，字段含隐私时应传 callable 自定义错误信息。

## 7. 怎么选：ProviderStrategy 还是 ToolStrategy

决策只问一个问题——**这个 Agent 带工具吗？**

**不带工具**：用 `ProviderStrategy`。

- 前提是你仔细选了模型服务商：它必须支持 `json_schema`。
- 这时格式约束由服务端保证，最省事，也最不容易出错。

**带工具**：用 `ToolStrategy`。

- 因为工具调用本身已经占用了模型的"按格式输出"通道，再让服务商做一层结构化会打架；用工具路径承载结构化输出更稳。

一句话：**没工具走服务端格式（Provider），有工具走工具格式（Tool）**。

两种策略的差异可以对照着看：

| 对比项         | ProviderStrategy              | ToolStrategy                       |
| -------------- | ----------------------------- | ---------------------------------- |
| 约束位置       | 服务商接口层（`json_schema`） | 框架层（格式工具 + `tool_choice`） |
| 有没有工具调用 | 没有                          | 有，强制一次                       |
| 模型要求       | 必须支持 `json_schema`        | 只要会 tool calling                |
| Agent 带工具时 | 会和工具通道打架              | 推荐，走同一通道                   |
| 拿到结果       | 直接是符合 schema 的 JSON     | 校验后的 Pydantic 对象             |
