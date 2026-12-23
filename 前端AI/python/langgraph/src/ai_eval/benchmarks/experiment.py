from typing import Any, cast

from langfuse import get_client
from langfuse._client.constants import LANGFUSE_SDK_EXPERIMENT_ENVIRONMENT
from langfuse.api import DatasetItem
from langgraph_sdk import get_client as get_agent_client

from ai_eval.config.benchmark_settings import benchmark_settings
from .dataset import get_items
from .evaluators import content_eval, emotional_eval, weighted_average_evaluator


langfuse = get_client()


async def experiment_task(*, item: DatasetItem, **kwargs):
    """
    针对每一个数据集运行的任务，需要通过真实的模型去跑。
    此次的AI不应该被评估，因为他的环境是default，所以被评估了。 我们应该修改一下他的环境。
    """
    async with get_agent_client(
        url=benchmark_settings.agent_server,
        headers={"Authorization": f"Bearer {benchmark_settings.user_id}"},
    ) as client:
        # assistant_id 直接传 graph_id：LangGraph Server 找不到对应 assistant 时，
        # 会按该图临时隐式实例化一个默认 assistant 来运行，无需预先 assistants.create。
        # thread_id=None 表示不复用线程，每次 run 独立执行。
        # 通过 metadata 把实验上下文传给 agent server 的 trace_wrapper：
        # - trace_environment 对齐 Langfuse 评估实验环境，避免落入 default 被误判；
        # - trace_id / parent_span_id 让 agent 的 trace 挂到当前实验 task observation 下。
        final_state = cast(
            dict[str, Any],
            await client.runs.wait(
                thread_id=None,
                assistant_id=benchmark_settings.graph_id,
                input={"messages": [{"role": "user", "content": item.input}]},
                metadata={
                    "trace_environment": LANGFUSE_SDK_EXPERIMENT_ENVIRONMENT,
                    "trace_id": langfuse.get_current_trace_id(),
                    "parent_span_id": langfuse.get_current_observation_id(),
                },
            ),
        )

    return final_state["messages"][-1]["content"]


async def run_experiment(name: str, dataset_name: str, description: str | None = ""):
    items = get_items(dataset_name)
    evaluators = [await content_eval(), await emotional_eval()]

    # 运行实验
    return langfuse.run_experiment(
        # 给实验取个名字
        name=name,
        # 如果不配置，则使用name+当前时间自动生成
        run_name=None,
        description=description,
        # 此次实验针对哪些数据项
        data=items,
        task=experiment_task,  # type: ignore
        evaluators=evaluators,
        composite_evaluator=weighted_average_evaluator
    )


if __name__ == "__main__":
    import asyncio

    asyncio.run(run_experiment("主agent回归实验", "评估测试"))
