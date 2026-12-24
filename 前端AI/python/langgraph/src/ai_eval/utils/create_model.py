from typing import Any, cast

from ..config import anthropic_settings
from ..config import openai_settings
from langchain.chat_models import init_chat_model


def create_model(**kwargs):
    
    config: dict[str, Any] = {
        "model": openai_settings.default_model,
        "model_provider": "openai",
    }

    config.update(kwargs)
    if config.get("model_provider") == "anthropic":
        config.setdefault("thinking", {"type": "disabled"})

    print(f"[jie.chen] {config}")
    model = init_chat_model(**cast(Any, config))

    return model
