
from langchain.agents.middleware import Runtime, after_agent
from langchain.messages import AIMessage, HumanMessage, ToolMessage

from ai_eval.agents.main_agent_state import MainAgentState

STRUCTURED_RESPONSE_PREFIX = "Returning structured response:"


@after_agent
def turn_summary(state: MainAgentState, runtime: Runtime):
    """
    修改整个trace中的图状态消息，只将有作用的消息，保留下来到新的图状态turn_summary中。
    上报之后的评估上下文context使用图状态turn_summary字段里面的消息内容。
    """
    # 取出图状态的message
    messages = state.get("messages", [])

    # [ { role: user, content: xxxx } ]
    result = []
    for message in messages:
        # 用户消息
        if isinstance(message, HumanMessage):
            result.append({"role": message.type, "content": message.content})
        # AI 最终回复：没有工具调用才算，带 tool_calls 的是中间决策消息
        elif isinstance(message, AIMessage) and not message.tool_calls:
            result.append({"role": message.type, "content": message.content})
        # 只保留结构化输出工具的返回结果，普通工具调用结果不要
        elif isinstance(message, ToolMessage) and str(message.content).startswith(
            STRUCTURED_RESPONSE_PREFIX
        ):
            result.append({"role": message.type, "content": message.content})

    # 最终将数组返回，修改图状态的 turn_summary
    return {"turn_summary": result}
