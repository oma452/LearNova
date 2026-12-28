import io
import json

import pytest
from pypdf import PdfWriter

from src.Stores.LLM.Providers.fake_provider import FakeLLMProvider
from src.utils.pdf_processor import PDFProcessor, TextChunker


def test_fake_embedder_deterministic_and_semantic():
    fake = FakeLLMProvider()
    a = fake.embed_text("photosynthesis glucose oxygen")[0]
    assert a == fake.embed_text("photosynthesis glucose oxygen")[0]
    from src.Chatbot.retrieval import cosine

    near = cosine(a, fake.embed_text("glucose oxygen photosynthesis plants")[0])
    far = cosine(a, fake.embed_text("quantum chromodynamics lattice gauge")[0])
    assert near > far


def test_fake_generation_cites_context():
    fake = FakeLLMProvider()
    out = fake.generate_text(
        "Context:\n[1] Water boils at 100 degrees. More text.\n[2] Ice melts at 0 degrees."
    )
    assert "[1]" in out and "100" in out


def test_fake_classifier_json():
    fake = FakeLLMProvider()
    out = json.loads(fake.generate_text("Classify this request as JSON: make me a roadmap"))
    assert out["request_type"] == "roadmap"


async def test_chunking_sizes_and_overlap():
    text = ("Photosynthesis is how plants make food. " * 60).strip()
    chunks = await TextChunker.chunk_text(text, chunk_size=700, chunk_overlap=150)
    assert len(chunks) > 1
    assert all(len(c) <= 1500 for c in chunks)


async def test_chunking_empty_and_garbage():
    assert await TextChunker.chunk_text("") == []
    assert await TextChunker.chunk_text("   \n  ") == []
    with pytest.raises(ValueError):
        await TextChunker.chunk_text("x" * 500, strategy="nope")


async def test_pdf_extraction_and_garbage_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    with pytest.raises(ValueError):
        await PDFProcessor.extract_text_from_pdf(buf.getvalue())
    with pytest.raises(ValueError):
        await PDFProcessor.extract_text_from_pdf(b"not a pdf at all")
    text = await PDFProcessor.extract_text_from_txt("التمثيل الضوئي".encode())
    assert "التمثيل" in text
