import logging
from types import SimpleNamespace

import pytest

from src.Api.utils import JWTHandler
from src.Chatbot.Agent.Graph.chatbot_graph import ChatbotGraph
from src.Chatbot.Agent.Nodes.request_classifier_node import RequestClassifierNode
from src.Models.services.id_generation_service import IDGenerationService
from src.Stores.VectorDB.Providers.pgvector_provider import validate_identifier


def test_jwt_roundtrip_and_expiry_from_settings():
    token = JWTHandler.create_access_token({"id": "22001", "role": "student"})
    decoded = JWTHandler.decode_token(token)
    assert decoded["user"]["id"] == "22001"
    assert JWTHandler.JTI_EXPIRY == 30 * 60  # conftest sets 30 minutes
    assert JWTHandler.decode_token("garbage.token.value") is None


def test_id_role_detection():
    assert IDGenerationService.get_user_role_from_id("22001")
    assert IDGenerationService.generate_parent_id("22001").startswith("P")
    with pytest.raises(ValueError):
        IDGenerationService.get_user_role_from_id("XXXXX")


def test_classifier_parsing_malformed():
    node = SimpleNamespace(logger=logging.getLogger("test"))
    parse = RequestClassifierNode._parse_classification_response
    assert (
        parse(node, '{"request_type": "roadmap", "confidence_score": 0.9}')["request_type"]
        == "roadmap"
    )
    assert (
        parse(node, 'sure! here: {"request_type": "irrelevant"} hope that helps')["request_type"]
        == "irrelevant"
    )
    assert parse(node, "not json at all, roadmap please")["request_type"] == "roadmap"
    assert parse(node, '{"request_type": "banana", "confidence_score": 5}') == {
        "request_type": "lesson_question",
        "confidence_score": 1.0,
    }
    assert parse(node, "")["request_type"] == "lesson_question"


def test_graph_routing_and_revision_cap():
    g = ChatbotGraph
    assert g._route_after_classification(object(), {"request_type": "roadmap"}) == "roadmap"
    assert g._route_after_classification(object(), {"request_type": "???"}) == "irrelevant"
    assert g._route_after_approval(object(), {"roadmap_approved": True}) == "approved"
    assert g._route_after_approval(object(), {"roadmap_approved": False}) == "denied"
    # revision cap of 2
    assert (
        g._route_after_quality_check(object(), {"needs_enhancement": True, "revision_count": 1})
        == "enhance"
    )
    assert (
        g._route_after_quality_check(object(), {"needs_enhancement": True, "revision_count": 2})
        == "format"
    )
    assert g._route_after_enhancement(object(), {"revision_count": 2}) == "format"


def test_sql_identifier_validation_fuzz():
    assert validate_identifier("lesson_chunks_1") == "lesson_chunks_1"
    for bad in ["x; DROP TABLE users", "a b", "1abc", "", "a-b", "x--", None, 42, "a" * 100]:
        with pytest.raises(ValueError):
            validate_identifier(bad)
