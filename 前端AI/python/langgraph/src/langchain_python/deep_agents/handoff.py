

from typing import NotRequired

from langchain.agents import AgentState
from langgraph.graph.state import START, StateGraph

from .web_agent import agent as web_agent
from .coding_agent import agent as coding_agent

# 定义图状态
class MyGraphState(AgentState):
    active_agent: NotRequired[str]  # 当前活跃的Agent

graph = StateGraph(state_schema=MyGraphState)

# 创建节点
graph.add_node("web_agent", web_agent)
graph.add_node("coding_agent", coding_agent)


# 连接边

graph.add_conditional_edges(START, lambda state: state.get("active_agent", "web_agent"), ["web_agent", "coding_agent"])


# 编译图
agent = graph.compile()
