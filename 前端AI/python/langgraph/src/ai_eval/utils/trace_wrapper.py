from contextlib import asynccontextmanager
from typing import Any

from langfuse import propagate_attributes
from langfuse.langchain import CallbackHandler
from langfuse.types import TraceContext
from langchain_core.runnables import RunnableConfig
from langgraph_sdk.runtime import ServerRuntime


def trace_wrapper(agent_factory):
    @asynccontextmanager
    async def _trace(config: RunnableConfig, runtime: ServerRuntime):
        metadata: dict[str, Any] = config.get("metadata") or {}
        env = metadata.get("trace_environment")
        trace_id = metadata.get("trace_id")
        parent_span_id = metadata.get("parent_span_id")

        trace_context: TraceContext | None = None
        if isinstance(trace_id, str):
            trace_context = (
                {"trace_id": trace_id, "parent_span_id": parent_span_id}
                if isinstance(parent_span_id, str)
                else {"trace_id": trace_id}
            )

        with propagate_attributes(environment=env):
            trace_handler = CallbackHandler(trace_context=trace_context)
            agent = await agent_factory()
            thread_id = config.get("configurable", {}).get("thread_id")
            assert runtime.user is not None
            agent = agent.with_config(
                callbacks=[trace_handler],
                metadata={
                    "langfuse_session_id": thread_id,
                    "langfuse_user_id": runtime.user.identity,
                },
            )

            yield agent

    return _trace
