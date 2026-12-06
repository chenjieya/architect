from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from langchain.chat_models import init_chat_model
from langchain_python.tools import tools
from langchain_python.core.config import anthropic_settings

model = init_chat_model(
    model=anthropic_settings.default_model,
    model_provider="anthropic",
    thinking={"type": "disabled"}
)

agent = create_deep_agent(
    model=model,
    tools=tools,
    backend=FilesystemBackend(root_dir="/Users/chenjie/Desktop/FutureArchitect/前端AI/python/langgraph/src/langchain_python/temp"),
)
