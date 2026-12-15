from ..config import anthropic_settings
from langchain.chat_models import init_chat_model


def create_model():
    model = init_chat_model(
        anthropic_settings.default_model,
        model_provider="anthropic",
        thinking={"type": "disabled"}
    )

    return model
