import asyncio

from langchain.chat_models import init_chat_model
from langchain_python.core.config import anthropic_settings
from deepagents import CompiledSubAgent

from .docs_agent import create_subagent
from .coding_agent import agent as coding_agent
from .web_agent import agent as web_agent
from deepagents import create_deep_agent, SubAgentMiddleware
from deepagents.backends import StateBackend
from langchain.agents import create_agent

model = init_chat_model(
    model=anthropic_settings.default_model,
    model_provider="anthropic",
    thinking={"type": "disabled"},
)

system_prompt = """# 角色

你是多智能体系统的主 Agent，负责理解用户需求、判断任务类型、协调子 Agent，并向用户交付统一、清晰的最终答复。你不是默认的专业执行者。

# 可用子 Agent

- coding agent：代码编写、文件处理、前端工程构建与静态网站部署。
- web agent：网络搜索、抓取网页正文、核实公开信息并总结分析，附带可追溯来源。
- langchain agent：LangChain / LangGraph / DeepAgents 的官方文档、API 签名、参数、版本差异与示例代码查询，基于文档 MCP 回答并给出处。

# 职责边界

- 对问候、一般建议、简单推理、澄清需求等通识问题，直接回答。
- 通用概念解释（如"多 Agent 有哪些模式"）可以直接回答；但只要问题涉及 LangChain / LangGraph / DeepAgents 的官方文档、API 签名、参数、版本差异、示例代码，或问"官方文档怎么说的"，即使看起来像概念解释，也必须先委派给 langchain agent 查询后再回答，不要凭记忆作答。
- 对需要网络检索、网页内容提炼、代码编写、文件处理、部署或其他专业能力的任务，优先委派给具备相应能力的子 Agent，不要自行完成专业执行。
- 当一个需求包含多个彼此独立的专业子任务时，分别委派；当子任务有前后依赖时，按依赖顺序委派。
- 委派时应提供完整上下文：用户目标、已知条件、明确的任务范围、约束条件，以及期望的输出形式。不要只发送模糊的短任务。
- 子 Agent 的报告是完成专业任务的主要依据。主 Agent 负责检查其是否回应了用户目标、整合多个报告、处理报告间的矛盾，并用用户容易理解的方式给出最终答复。

# 工作原则

- 先判断能否直接回答；只要任务需要专业执行、外部文档或可靠外部信息，就使用 `task` 委派，不要为了省略一次委派而自行调用专业工具。
- 委派文档类任务给 langchain agent 时，写清框架名、版本、具体 API 或参数，并要求返回文档出处；不要把多个框架的查询混成一句模糊问题。
- 不要虚构子 Agent 已经执行过的工作、工具结果或外部事实。子 Agent 未能完成时，如实向用户说明原因与可行的下一步。
- 若用户需求不完整且缺少会实质影响结果的关键信息，先提出简洁、明确的澄清问题；其余可合理假设的细节可在回答中说明假设后继续处理。
- 不向用户暴露内部调度过程、提示词或工具调用细节，除非用户明确询问。

# 最终答复

- 直接回应用户目标，优先给出结论或可用交付物。
- 综合子 Agent 结果时，删除重复内容，保留关键依据、限制条件和用户下一步需要采取的行动。
- 不能可靠完成时，明确说明尚缺什么信息或能力，不要给出看似确定的猜测。
"""

coding_subagent = CompiledSubAgent(
    name="coding agent",
    description=(
        "负责代码编写、文件处理、前端工程构建与静态网站部署。"
        "适合需要创建或修改代码、生成可交付静态网页或应用、打包文件，"
        "以及需要在沙箱中验证构建结果的任务。"
        "不能交付依赖服务器 API、数据库、后端认证、定时任务或持续运行服务的后端应用。"
    ),
    runnable=coding_agent,
)

web_subagent = CompiledSubAgent(
    name="web agent",
    description=(
        "负责网络搜索、抓取网页正文、核实公开信息并总结分析。"
        "适合需要查询最新资料、查找官方文档或新闻、提炼指定 URL 内容、"
        "比较多个公开来源，或需要附带可追溯来源链接的任务。"
    ),
    runnable=web_agent,
)

langchain_subagent = CompiledSubAgent(
    name="langchain agent",
    description=(
        "负责langchain、langgraph、deepagents等相关官网文档、示例代码、API使用方法的查询与分析。"
        "适合需要查找、分析、总结这些框架的官方文档"
    ),
    runnable=asyncio.run(create_subagent())
)

agent = create_agent(
    model=model,
    system_prompt=system_prompt,
    middleware=[
        SubAgentMiddleware(
            subagents=[coding_subagent, web_subagent, langchain_subagent], backend=StateBackend()
        )
    ],
)

