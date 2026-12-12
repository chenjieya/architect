from deepagents import create_deep_agent
from langchain_python.core.mock_model import mock_model
from deepagents.backends import FilesystemBackend

model = mock_model(
    {
        "responses": [
            {
                "tool_calls": [
                    {
                        "name": "read_file",
                        "args": {
                            "file_path": "./红楼梦.txt",
                            "offset": 100,
                            "limit": 200,
                        },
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

# read_file工具增加offset参数，主要解决的是新消息防爆。防止一次性读取过多的内容，导致模型无法处理。offset参数表示从文件的第几个字节开始读取，limit参数表示最多读取多少个字节。
# 但是这主要是通过模型控制的参数，所以还需要一个兜底方案，就是当工具节点返回的内容过长的时候，直接截断返回的内容，并指向大文件的引用。
agent = create_deep_agent(
    model=model,
    backend=FilesystemBackend(
        root_dir="/Users/chenjie/Desktop/FutureArchitect/前端AI/python/langgraph/src/langchain_python/temp/files"
    ),
)

