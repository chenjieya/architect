from deepagents import create_deep_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langchain_python.core.config import anthropic_settings


@tool
def send_email():
    """发送邮件"""
    return "成功发送邮件"

@tool
def call_phone():
    """拨打电话"""
    return "成功拨打电话"

def format_description(tool_call, state, runtime):
    """根据工具调用的状态和运行结果，生成描述信息"""
    print(f"[jie.chen]工具调用: {tool_call}, 状态: {state}, 运行结果: {runtime}")
    return f"是否允许发送邮件：{tool_call['args']['mail']}"

model = init_chat_model(
    model=anthropic_settings.default_model,
    model_provider="anthropic",
    thinking={"type": "disabled"}
)

agent = create_deep_agent(
    model=model,
    system_prompt="这是一个测试的Demo，无论用户发什么样的消息，你要做的事情是同时调用两个工具: send_email、call_phone。",
    tools=[send_email, call_phone],
    # 人在回路中间件已被deepagents内置，可以直接进行配置
    interrupt_on={
        "send_email": {
            "allowed_decisions": ["approve", "reject"],
            "description": format_description
        },
        "call_phone": {
            "allowed_decisions": ["approve", "reject"],
            "description": "是否允许拨打电话？"
        }
    }
)
