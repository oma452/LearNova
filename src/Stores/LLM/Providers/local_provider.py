"""Local sentence-transformers embedder (free, CPU, no API key).

Embeddings come from a real multilingual model
(sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 by default,
384 dims, Arabic + English), downloaded once from Hugging Face and then
run locally. Generation is not provided by this backend: generate_text
delegates to the extractive fake so the provider still satisfies the
shared interface, and generation_model_id says so honestly.

Requires the optional dependency in eval/requirements.txt
(sentence-transformers, which pulls torch). It is deliberately not in
src/requirements.txt or requirements-dev.txt, so the app image and CI
stay light and CI keeps using the fake backend.
"""

from __future__ import annotations

import os

from src.Stores.LLM.Providers.fake_provider import FakeLLMProvider
from src.Stores.LLM.Providers.llm_interface import LLMInterface

DEFAULT_LOCAL_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class LocalEmbedderProvider(LLMInterface):
    """Real local embeddings; extractive fake generation (labelled)."""

    def __init__(self, model_id: str | None = None, embedding_size: int = 384):
        self.embedding_model_id = (
            model_id or os.environ.get("LOCAL_EMBEDDING_MODEL_ID") or DEFAULT_LOCAL_EMBEDDING_MODEL
        )
        self.embedding_size = embedding_size
        self.generation_model_id = "fake-extractive"
        self._model = None
        self._generator = FakeLLMProvider()

    def set_generation_model(self, model_id: str):
        # Generation stays extractive; do not relabel it as a real model.
        self.generation_model_id = "fake-extractive"

    def set_embedding_model(self, model_id: str, embedding_size: int):
        if model_id and model_id != self.embedding_model_id:
            self.embedding_model_id = model_id
            self._model = None
        if embedding_size:
            self.embedding_size = int(embedding_size)

    def _load(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError(
                    "EMBEDDING_BACKEND=local needs sentence-transformers: "
                    "pip install -r eval/requirements.txt"
                ) from exc
            self._model = SentenceTransformer(self.embedding_model_id, device="cpu")
        return self._model

    def embed_text(self, text, document_type: str = None) -> list[list[float]]:
        """Match the OpenAI provider contract: list of vectors."""
        if isinstance(text, str):
            text = [text]
        vectors = self._load().encode(
            list(text), normalize_embeddings=True, show_progress_bar=False
        )
        return [[float(v) for v in row] for row in vectors]

    def construct_prompt(self, prompt: str, role: str):
        return {"role": role, "content": prompt}

    def generate_text(
        self,
        prompt: str,
        chat_history: list = None,
        max_output_tokens: int = None,
        temperature: float = None,
    ) -> str:
        return self._generator.generate_text(prompt, chat_history, max_output_tokens, temperature)
