import io

import pytest
from fastapi import UploadFile

from src.Stores.LLM.Providers.fake_provider import FakeLLMProvider
from src.utils.embeddings import EmbeddingGenerator
from src.utils.file_validation import FileValidator


async def test_embedding_generator_with_fake():
    gen = EmbeddingGenerator(FakeLLMProvider())
    vec = await gen.generate_embedding("photosynthesis")
    assert len(vec) == gen.get_embedding_dimensions()
    batch = await gen.generate_embeddings_batch(["a b", "c d"])
    assert len(batch) == 2
    with pytest.raises(Exception):
        await gen.generate_embedding("")


def test_generate_lesson_filename_sanitises():
    name = FileValidator.generate_lesson_filename("../../etc/passwd.pdf", "lesson-1")
    assert ".." not in name and "/" not in name


async def test_validate_rejects_wrong_extension():
    upload = UploadFile(filename="evil.exe", file=io.BytesIO(b"MZ"))
    result = await FileValidator.validate_and_prepare_file(upload)
    assert result["is_valid"] is False
