from deepagents import create_deep_agent
from langchain_python.core.mock_model import mock_model
from deepagents.backends import FilesystemBackend, CompositeBackend
from langchain.tools import tool

model = mock_model(
    {
        "responses": [
            {
                "tool_calls": [
                    {
                        "name": "large_result",
                        "args": {},
                    }
                ]
            }
        ],
        "rules": [
            {
                "when": {"last_message": "tool_result"},
                "respond": {"reasoning": "", "text": "工具调用完成"},
            }
        ],
    }
)


@tool
def large_result():
    "工具会返回超大的结果"
    return ",".join([str(i) for i in range(100000)])

# large_result工具会返回超大的结果，主要是为了测试工具调用返回的结果过大时，模型是否能够正确处理。
# 主要是通过warp_tool_result中间件来处理的，消息过大直接截断返回，并指向大文件的引用。
agent = create_deep_agent(
    model=model,
    backend=CompositeBackend(
        default=FilesystemBackend(
            root_dir="/Users/chenjie/Desktop/FutureArchitect/前端AI/python/langgraph/src/langchain_python/temp/files"
        ),
        routes={},
        artifacts_root="/.deepagents",
    ),
    tools=[large_result],
)

