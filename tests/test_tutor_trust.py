"""Phase 3: citations, abstention, roadmap resume across requests."""

import logging

from langgraph.checkpoint.memory import MemorySaver

from src.Chatbot.Agent.Nodes.lesson_qa_node import LessonQANode
from src.Stores.LLM.Providers.fake_provider import FakeLLMProvider


def make_node(chunks):
    node = object.__new__(LessonQANode)
    node.llm_client = FakeLLMProvider()
    node.logger = logging.getLogger("test")
    node.mcp_tool = None
    return node


CHUNK = {
    "lesson_id": "lesson-1",
    "lesson_title": "Photosynthesis",
    "chunk_id": "chunk-1",
    "content": "Photosynthesis converts sunlight and water into glucose and oxygen.",
    "similarity_score": 0.9,
    "page": 3,
    "metadata": {"page": 3},
}


async def test_answer_has_sources_from_retrieved_set():
    node = make_node([CHUNK])

    async def fake_retrieve(q, ids):
        return [CHUNK]

    node._get_student_lesson_ids = lambda sid: _async(["lesson-1"])
    node._retrieve_lesson_content = fake_retrieve
    state = {"user_message": "How does photosynthesis work?", "student_id": "22001"}
    out = await node.execute(state)
    assert out["abstained"] is False
    assert out["sources"][0]["chunk_id"] == "chunk-1"
    assert out["sources"][0]["page"] == 3
    assert "[1]" in out["lesson_response"]


async def _async(v):
    return v


async def test_unanswerable_abstains_in_question_language():
    node = make_node([])
    weak = dict(CHUNK, similarity_score=0.01)
    node._get_student_lesson_ids = lambda sid: _async(["lesson-1"])
    node._retrieve_lesson_content = lambda q, ids: _async([weak])
    out = await node.execute({"user_message": "What is quantum gravity?", "student_id": "1"})
    assert out["abstained"] is True
    assert "could not find" in out["lesson_response"]
    assert out["sources"] == []
    out_ar = await node.execute({"user_message": "ما هي الجاذبية الكمية؟", "student_id": "1"})
    assert "لم أجد" in out_ar["lesson_response"]


async def test_roadmap_approve_resumes_across_graph_instances():
    """Two separate graph builds sharing one checkpointer = two HTTP requests.

    In production the shared store is Postgres (AsyncPostgresSaver); here a
    shared MemorySaver stands in for the persistent store.
    """
    from src.Chatbot.Agent.Graph.chatbot_graph import ChatbotGraph

    store = MemorySaver()
    fake = FakeLLMProvider()

    def build():
        # Full init with dummy session/redis/mcp (roadmap path only calls LLM).
        # with dummy session/redis/mcp (nodes only call LLM for roadmap path).
        return ChatbotGraph(
            llm_provider=fake, session=None, redis_client=None, mcp_server=None
        ).build_graph(checkpointer=store)

    state = {
        "user_message": "make me a roadmap for biology",
        "session_id": "sess-1",
        "student_id": "22001",
        "timestamp": "2026-12-28T00:00:00",
        "final_response": "",
        "request_type": "lesson_question",
        "confidence_score": 0.0,
        "lesson_context": None,
        "lesson_response": None,
        "sources": [],
        "abstained": False,
        "roadmap_approved": None,
        "roadmap_content": None,
        "needs_enhancement": False,
        "enhancement_feedback": None,
        "revision_count": 0,
    }
    config = {"configurable": {"thread_id": "sess-1"}}
    first = build()
    async for _ in first.astream(state, config=config):
        pass
    snapshot = await first.aget_state(config)
    assert snapshot.next  # interrupted before approval gate

    second = build()  # new request, new graph, same persistent store
    await second.aupdate_state(config, {"roadmap_approved": True})
    result = None
    async for output in second.astream(None, config=config):
        if output:
            result = list(output.values())[-1]
    assert result is not None
    assert result.get("roadmap_approved") is True


async def test_demo_ui_is_served():
    import httpx

    from src.main import app

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/demo/")
        assert res.status_code == 200
        assert "LearNova Demo" in res.text
        routes = {r.path for r in app.routes}
        assert "/api/v1/students/chatbot/roadmap/{session_id}/approve" in routes
        assert "/api/v1/students/chatbot/roadmap/{session_id}/deny" in routes
