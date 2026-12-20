
from typing import TypeVar

from langchain.agents import AgentState
from langchain.agents.middleware import wrap_model_call
from langfuse import propagate_attributes

StateT = TypeVar("StateT", bound=AgentState)

# 系统提示词和上报追踪的 连接
def create_prompt_link_middleware(prompt, state_schema: type[StateT] = AgentState):
    @wrap_model_call(state_schema=state_schema)
    async def link_prompt(request, handler):
        with propagate_attributes(prompt=prompt):
            return await handler(request)

    return link_prompt
