from .llm_enums import LLMEnums
from .Providers.fake_provider import FakeLLMProvider
from .Providers.local_provider import LocalEmbedderProvider
from .Providers.openai_provider import OpenAIProvider


class LLMProviderFactory:
    def __init__(self, config: dict):
        self.config = config

    def create(self, provider: str):
        if str(provider).upper() == LLMEnums.FAKE.value:
            return FakeLLMProvider()
        if str(provider).upper() == LLMEnums.LOCAL.value:
            return LocalEmbedderProvider(
                model_id=getattr(self.config, "LOCAL_EMBEDDING_MODEL_ID", None)
            )
        if str(provider).upper() == LLMEnums.OPENAI.value:
            return OpenAIProvider(
                api_key=self.config.OPENAI_API_KEY,
                default_input_max_characters=self.config.INPUT_DEFAULT_MAX_CHARACTERS,
                default_generation_max_output_tokens=self.config.GENERATION_DEFAULT_MAX_TOKENS,
                default_generation_temperature=self.config.GENERATION_DEFAULT_TEMPERATURE,
            )
        raise ValueError(f"Unknown LLM provider: {provider!r} (expected OPENAI, FAKE or LOCAL)")
