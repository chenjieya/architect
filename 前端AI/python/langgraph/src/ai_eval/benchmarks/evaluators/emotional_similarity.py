from ai_eval.utils import get_prompt

from .create_score_evaluator import create_score_evaluator


async def emotional_eval():
    # 获取系统提示词和配置
    prompt = await get_prompt("emotional_eval")

    return create_score_evaluator(
        prompt_template=prompt.compile(),
        evaluator_name=prompt.config.get("eval_name", "")
    )


