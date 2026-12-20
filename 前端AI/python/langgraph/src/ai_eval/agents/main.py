from deepagents import create_deep_agent
from deepagents.middleware.subagents import CompiledSubAgent

from ai_eval.middlewares import create_prompt_link_middleware, turn_summary
from .web import web_agent_factory
from ai_eval.tools import get_current_time, ask_user_question
from ai_eval.utils import create_model, trace_wrapper, get_prompt
from .main_agent_state import MainAgentState

async def agent_factory():
    # 子agent
    web_agent = await web_agent_factory()
    
    # 主agent的信息=>通过langfuse配置的
    prompt = await get_prompt("main_agent")
    model = create_model(**prompt.config.get("model_config", {}))

    # 子agent的信息
    web_sub_prompt = await get_prompt("web_agent")

    web_sub_agent = CompiledSubAgent(
        name="web_agent",
        description=web_sub_prompt.config.get("description", ""),
        runnable=web_agent
    )


    agent = create_deep_agent(
        model,
        tools=[get_current_time, ask_user_question],
        system_prompt=prompt.compile(),
        state_schema=MainAgentState,
        subagents=[web_sub_agent],
        middleware=[
            create_prompt_link_middleware(prompt, state_schema=MainAgentState),
            turn_summary,
        ]
    )

    return agent

# 这个是languse追踪上报
agent_factory_with_trace = trace_wrapper(agent_factory)
