#!/bin/bash
curl -X POST "http://localhost:8000/api/v1/students/chatbot/chat" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <set LEARNOVA_TEST_TOKEN>" \
  -d '{"message": "What is photosynthesis?", "session_id": "test_session_001"}' \
  --max-time 30