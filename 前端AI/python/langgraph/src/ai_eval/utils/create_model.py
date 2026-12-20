from ..config import anthropic_settings
from langchain.chat_models import init_chat_model


def create_model(**kwargs):
    
    config = {
        "model": anthropic_settings.default_model,
        "model_provider": "anthropic",
        "thinking": {"type": "disabled"}
    }

    config.update(kwargs)
    
    print(f"[jie.chen] {config}")
    model = init_chat_model(**config)

    return model
