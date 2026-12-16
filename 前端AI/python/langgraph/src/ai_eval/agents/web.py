from langchain.agents import create_agent
from ai_eval.middlewares import create_prompt_link_middleware
from ai_eval.tools.time import get_current_time
from ai_eval.tools.web import fetch_url, web_search
from ai_eval.utils import create_model, trace_wrapper, get_prompt


async def web_agent_factory():
    web_sub_prompt = await get_prompt("web_agent")
    
    model = create_model(**web_sub_prompt.config.get("model_config", {}))

    agent = create_agent(
        model=model,
        tools=[web_search, fetch_url, get_current_time],
        system_prompt=web_sub_prompt.compile(),
        middleware=[create_prompt_link_middleware(web_sub_prompt)]
    )
    return agent


web_agent_factory_with_trace = trace_wrapper(web_agent_factory)
