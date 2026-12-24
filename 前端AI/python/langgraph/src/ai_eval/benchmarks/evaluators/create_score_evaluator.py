from typing import Any

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langfuse import Evaluation, get_client
from langfuse.experiment import EvaluatorFunction

from .schemas import EvaluationResult
from ai_eval.utils import create_model


def create_score_evaluator(prompt_name: str) -> EvaluatorFunction:
    prompt = get_client().get_prompt(prompt_name)
    prompt_template = prompt.compile()
    evaluator_name = prompt.config.get("eval_name", "")

    async def similarity(
        *,
        input: Any,
        output: Any,
        expected_output: Any = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> Evaluation:
        
        if not output:
            return Evaluation(
                name=evaluator_name,
                value=0,
                comment="模型没有实际输出",
                data_type="NUMERIC"
            )
        model = create_model()
        agent = create_agent(
            model=model,
            response_format=EvaluationResult
        )

        prompt_text = prompt_template.format(
            input=input, output=output, expected_output=expected_output
        )

        result = await agent.ainvoke(input={"messages": [HumanMessage(prompt_text)]})

        score = result["structured_response"].score
        reason = result["structured_response"].reason

        return Evaluation(
            name=evaluator_name,
            value=score,
            comment=reason,
            data_type="NUMERIC"
        )

    return similarity
