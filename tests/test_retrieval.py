import pytest

from src.Chatbot.retrieval import (
    Chunk,
    bm25_scores,
    build_cited_answer,
    detect_language,
    normalize_arabic,
    reciprocal_rank_fusion,
    search,
    should_abstain,
)
from src.Stores.LLM.Providers.fake_provider import FakeLLMProvider

fake = FakeLLMProvider()


def make_chunk(cid, lesson, text):
    return Chunk(cid, lesson, f"Lesson {lesson}", text, page=1, embedding=fake.embed_text(text)[0])


CHUNKS = [
    make_chunk(
        "c1",
        "bio",
        "Photosynthesis converts sunlight water and carbon dioxide into glucose and oxygen in chloroplasts.",
    ),
    make_chunk(
        "c2", "bio", "Mitochondria release energy from glucose during cellular respiration."
    ),
    make_chunk(
        "c3", "chem", "Acids donate protons and bases accept protons in a neutralisation reaction."
    ),
    make_chunk(
        "c4",
        "arabic",
        "التمثيل الضوئي يحول ضوء الشمس والماء وثاني أكسيد الكربون إلى جلوكوز وأكسجين.",
    ),
]


def test_arabic_normalisation():
    assert normalize_arabic("الإسلام") == "الاسلام"
    assert normalize_arabic("مدرسة") == "مدرسه"
    assert normalize_arabic("كتـــاب") == "كتاب"
    assert detect_language("ما هو التمثيل الضوئي؟") == "ar"
    assert detect_language("What is photosynthesis?") == "en"


def test_rrf_fusion():
    fused = reciprocal_rank_fusion([[0, 1, 2], [2, 0, 1]], k=60)
    assert fused[0] > fused[1]
    assert fused[2] > fused[1]


def test_bm25_ranks_exact_terms_first():
    scores = bm25_scores("photosynthesis glucose", [c.text for c in CHUNKS])
    assert scores[0] == max(scores) > 0


@pytest.mark.parametrize("mode", ["dense", "bm25", "hybrid", "hybrid_rerank"])
def test_all_modes_return_relevant_chunk(mode):
    q = "How does photosynthesis make glucose?"
    results = search(
        q,
        CHUNKS,
        fake.embed_text(q)[0],
        mode=mode,
        limit=2,
        reranker=lambda query, rs: list(reversed(rs)),
    )
    assert results
    assert results[0].chunk.chunk_id in {"c1", "c2", "c4"}


def test_cross_classroom_access_control():
    """A student enrolled only in 'chem' must never retrieve bio/arabic chunks."""
    q = "photosynthesis glucose sunlight"
    results = search(q, CHUNKS, fake.embed_text(q)[0], allowed_lesson_ids={"chem"}, limit=5)
    assert results
    assert all(r.chunk.lesson_id == "chem" for r in results)
    assert search(q, CHUNKS, fake.embed_text(q)[0], allowed_lesson_ids=set()) == []


def test_arabic_query_matches_arabic_chunk():
    q = "كيف يحول التمثيل الضوئي ضوء الشمس؟"
    results = search(q, CHUNKS, fake.embed_text(q)[0], mode="hybrid", limit=2)
    assert results[0].chunk.chunk_id == "c4"


def test_abstention_on_unanswerable():
    q = "What is the capital city of France and its population?"
    results = search(q, CHUNKS, fake.embed_text(q)[0], mode="hybrid", limit=3)
    assert should_abstain(results, threshold=0.35)
    assert should_abstain([], threshold=0.1)


def test_citations_come_from_retrieved_set():
    q = "photosynthesis glucose"
    results = search(q, CHUNKS, fake.embed_text(q)[0], limit=2)
    payload = build_cited_answer("Answer [1]", results)
    assert payload["cited_chunk_ids"] == [r.chunk.chunk_id for r in results]
    assert all(s["chunk_id"] in payload["cited_chunk_ids"] for s in payload["sources"])
    assert payload["sources"][0]["page"] == 1


def test_search_rejects_bad_inputs():
    with pytest.raises(ValueError):
        search("q", CHUNKS, mode="magic")
    with pytest.raises(ValueError):
        search("q", CHUNKS, limit=0)
    with pytest.raises(ValueError):
        search("q", CHUNKS, limit=-3)
