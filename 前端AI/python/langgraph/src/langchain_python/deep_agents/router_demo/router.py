from langgraph.constants import START
from langgraph.graph.state import StateGraph
from langgraph.types import Send
from .router_types import RouterState
from .router_node import router_node
from .unknown import unknown_node
from .it_agent import it_node
from .hr_agent import hr_node
from .administration_agent import administration_node
from .synthesize_node import synthesize_node

def after_router(state: RouterState):
    return [
        Send(route["agent_name"], route) for route in state["routes"]
    ]


# 创建图
agent = (
        StateGraph(RouterState)
        .add_node("router_node", router_node)
        .add_node("it", it_node)
        .add_node("administration", administration_node)
        .add_node("hr", hr_node)
        .add_node("unknown", unknown_node)
        .add_node("synthesize_node", synthesize_node)
        .add_edge(START, "router_node")
        .add_conditional_edges("router_node", after_router, ["it", "administration", "hr", "unknown"])
        .add_edge("it", "synthesize_node")
        .add_edge("administration", "synthesize_node")
        .add_edge("hr", "synthesize_node")
        .add_edge("unknown", "synthesize_node")
)


# 编译，编译交给langchain.json agent server，他会自动进行编译
