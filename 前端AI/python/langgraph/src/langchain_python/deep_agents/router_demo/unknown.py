
from .router_types import RouterConfig


def unknown_node(state: RouterConfig):
    query = state["query"]
    agent_name = state["agent_name"]
    answer = "无法处理的请求"

    return {
        "answers": [
            {
                "query": query,
                "agent_name": agent_name,
                "answer": answer
            }
        ]
    }

