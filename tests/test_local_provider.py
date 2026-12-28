"""Local embedder backend selection; must never download a model in CI."""

from types import SimpleNamespace

from src.Stores.LLM.llm_facatory import LLMProviderFactory
from src.Stores.LLM.Providers.local_provider import LocalEmbedderProvider


def test_factory_creates_local_provider_without_loading_model():
    config = SimpleNamespace(LOCAL_EMBEDDING_MODEL_ID=None)
    provider = LLMProviderFactory(config).create("local")
    assert isinstance(provider, LocalEmbedderProvider)
    assert provider.embedding_model_id.endswith("paraphrase-multilingual-MiniLM-L12-v2")
    assert provider.embedding_size == 384
    assert provider._model is None  # lazy: no download at construction


def test_local_generation_is_labelled_extractive():
    provider = LocalEmbedderProvider()
    assert provider.generation_model_id == "fake-extractive"
    provider.set_generation_model("some-real-model")
    assert provider.generation_model_id == "fake-extractive"
