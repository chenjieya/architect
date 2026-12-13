
from typing import Annotated, Literal, Required, TypedDict
from langchain.messages import HumanMessage
from langgraph.graph.message import AnyMessage, add_messages
from pydantic import BaseModel, Field



type AgentName = Literal["it", "hr", "administration", "unknown"] 

class RouterConfig(TypedDict):
    query: str
    agent_name: AgentName


class RouterAgentResult(BaseModel):
    routes: list[RouterConfig] = Field(description="路由的结果信息", min_length=1)


class Answer(RouterConfig):
    answer: str


def reducer_answer(prev, item):
    if item == "clear":
        # 新的一轮，清空上一轮的路由节点回复
        return []
    if not prev:
        return item
    return prev + item

class RouterState(TypedDict):
    query: str  # 单独记录用户发送的信息
    messages: Required[Annotated[list[AnyMessage], add_messages]]  # messages只存用户原始消息和最终的ai回复。 router中间经历的加工消息不存储
    routes: list[RouterConfig]
    answers: Annotated[list[Answer], reducer_answer]


async def agent_answer(state: RouterConfig, agent):
    query = state["query"]
    agent_name = state["agent_name"]
    result = await agent.ainvoke(input={"messages": [HumanMessage(query)]})
    answer = result["messages"][-1].content
    return {"answers": [{"query": query, "agent_name": agent_name, "answer": answer}]}
