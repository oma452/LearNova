"""Deterministic fake LLM + embedder for tests, CI and the demo.

No network, no API key, no cost. Embeddings are a hashed bag-of-words
projection, so texts sharing vocabulary land near each other and retrieval
tests are meaningful. Generation is extractive: it answers from numbered
context lines in the prompt and cites them as [1], [2], ...; classification
prompts get keyword-based JSON. This is a test double, not a model: numbers
produced with it measure the pipeline, never model quality.
"""

from __future__ import annotations

import hashlib
import json
import math
import re

from src.Chatbot.retrieval import tokenize
from src.Stores.LLM.Providers.llm_interface import LLMInterface

_ROADMAP_WORDS = ("roadmap", "study plan", "خطة", "جدول مذاكرة")
_IRRELEVANT_WORDS = ("weather", "football", "movie", "الطقس", "كرة القدم")


class FakeLLMProvider(LLMInterface):
    """Implements the existing LLM interface with deterministic behaviour."""

    def __init__(self, embedding_size: int = 256):
        self.generation_model_id = "fake-extractive"
        self.embedding_model_id = "fake-hashed-bow"
        self.embedding_size = embedding_size

    def set_generation_model(self, model_id: str):
        self.generation_model_id = model_id or self.generation_model_id

    def set_embedding_model(self, model_id: str, embedding_size: int):
        self.embedding_model_id = model_id or self.embedding_model_id
        if embedding_size:
            self.embedding_size = int(embedding_size)

    def embed_text(self, text, document_type: str = None) -> list[list[float]]:
        """Match the OpenAI provider contract: list of vectors."""
        if isinstance(text, str):
            text = [text]
        return [self._embed_one(t) for t in text]

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.embedding_size
        for token in tokenize(text or ""):
            digest = hashlib.md5(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "little") % self.embedding_size
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def construct_prompt(self, prompt: str, role: str):
        return {"role": role, "content": prompt}

    def generate_text(
        self,
        prompt: str,
        chat_history: list = None,
        max_output_tokens: int = None,
        temperature: float = None,
    ) -> str:
        text = prompt or ""
        lowered = text.lower()
        if "classif" in lowered and "json" in lowered:
            return json.dumps(self._classify(text))
        # Only the numbered lesson-content lines are sources; the prompt
        # instructions also contain [1]/[2] examples and must not be quoted.
        section = text
        if "RELEVANT LESSON CONTENT:" in text:
            section = text.split("RELEVANT LESSON CONTENT:", 1)[1].split("\nINSTRUCTIONS:", 1)[0]
        context = re.findall(r"^\[(\d+)\]\s*(.+)", section, re.MULTILINE)
        if context:
            # Extractive answer: first sentence of the top context lines, cited.
            parts = []
            for number, line in context[:3]:
                sentence = re.split(r"(?<=[.!؟])\s+", line.strip())[0]
                parts.append(f"{sentence} [{number}]")
            return " ".join(parts)
        return "I could not find this in your lessons."

    @staticmethod
    def _classify(text: str) -> dict:
        # The classification prompt itself lists "roadmap"/"weather" etc. as
        # categories and examples; scanning the whole prompt would classify
        # every request as roadmap. Only scan the user request segment.
        match = re.search(r'USER REQUEST:\s*"(.*?)"', text, re.DOTALL)
        lowered = (match.group(1) if match else text).lower()
        if any(w in lowered for w in _ROADMAP_WORDS):
            kind = "roadmap"
        elif any(w in lowered for w in _IRRELEVANT_WORDS):
            kind = "irrelevant"
        else:
            kind = "lesson_question"
        return {"request_type": kind, "confidence": 0.9, "reasoning": "fake keyword rules"}
