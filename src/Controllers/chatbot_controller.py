"""
Chatbot Controller

Business logic for chatbot operations including chat processing,
human-in-the-loop approval handling, and session management.
"""

import logging
import time
import uuid
from datetime import datetime
from typing import Optional

from redis import asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from src.Api.Schemes.chatbot_schemes import (
    ApprovalRequest,
    ApprovalResponse,
    ChatRequest,
    ChatResponse,
    SessionRefreshResponse,
)
from src.Chatbot.Agent.Graph.chatbot_graph import ChatbotGraph
from src.Chatbot.ChatSessions.chat_sessions import ChatSessionManager
from src.Chatbot.MCP.Servers.lesson_retrieval_server import LessonRetrievalServer
from src.Stores.LLM.Providers.openai_provider import OpenAIProvider

logger = logging.getLogger(__name__)


class ChatbotController:
    """
    Controller for handling chatbot operations.

    Manages the integration between the chatbot graph, session management,
    and human-in-the-loop approval workflows.
    """

    def __init__(
        self,
        session: AsyncSession,
        llm_provider: OpenAIProvider,
        redis_client: aioredis.Redis,
        mcp_server: LessonRetrievalServer,
        checkpointer=None,
    ):
        """
        Initialize the chatbot controller.

        Args:
            session: Database session
            llm_provider: OpenAI provider for LLM operations
            redis_client: Redis client for session management
            mcp_server: MCP server for lesson retrieval
        """
        self.session = session
        self.llm_provider = llm_provider
        self.redis_client = redis_client
        self.mcp_server = mcp_server

        # Initialize chatbot graph
        self.chatbot_graph = ChatbotGraph(
            llm_provider=llm_provider,
            session=session,
            redis_client=redis_client,
            mcp_server=mcp_server,
        )

        # Compile the graph
        self.compiled_graph = self.chatbot_graph.build_graph(checkpointer=checkpointer)

        # Initialize session manager
        self.session_manager = ChatSessionManager(redis_client)

        logger.info("ChatbotController initialized successfully")

    async def process_chat_message(
        self, chat_request: ChatRequest, student_unique_id: str
    ) -> ChatResponse:
        """
        Process a chat message from a student.

        Args:
            chat_request: Chat request with message and optional session_id
            student_unique_id: Unique ID of the student sending the message (e.g., "22009")

        Returns:
            ChatResponse: Response from the chatbot
        """
        started = time.perf_counter()
        session_id = chat_request.session_id or str(uuid.uuid4())
        # Ownership: a client-chosen session_id may only be used by the
        # student who claimed it. Roadmap approval is the student
        # confirming their own roadmap (see README demo flow), so the
        # owner check is also what stops approving someone else's.
        owner = await self.session_manager.claim_session(session_id, student_unique_id)
        if owner != student_unique_id:
            raise PermissionError("Chat session belongs to another student")
        try:
            # Prepare initial state
            initial_state = {
                "user_message": chat_request.message,
                "session_id": session_id,
                "student_id": student_unique_id,  # Use unique_id instead of UUID
                "timestamp": datetime.now().isoformat(),
                "final_response": "",
                "request_type": "lesson_question",  # Default value
                "confidence_score": 0.0,
                "lesson_context": None,
                "lesson_response": None,
                "roadmap_approved": None,
                "roadmap_content": None,
                "needs_enhancement": False,
                "enhancement_feedback": None,
                "revision_count": 0,
            }

            # Create thread configuration for LangGraph
            thread_config = {"configurable": {"thread_id": session_id}}

            # Execute the graph
            result = None
            needs_approval = False

            try:
                # Run the graph and get the final result
                async for output in self.compiled_graph.astream(
                    initial_state, config=thread_config
                ):
                    # The output is a dict with node_name -> state mapping
                    if output:
                        # Get the last output (final state)
                        result = list(output.values())[-1]

                # Check if we hit an interrupt (human approval needed)
                # We can detect this by checking if roadmap_approved is None and request_type is roadmap
                if (
                    result
                    and result.get("request_type") == "roadmap"
                    and result.get("roadmap_approved") is None
                ):
                    needs_approval = True
                    response_message = (
                        "Your roadmap request requires approval. Please wait for human review."
                    )
                else:
                    response_message = result.get(
                        "final_response", "I'm sorry, I couldn't process your request."
                    )

            except Exception:
                logger.exception("Graph execution error")
                response_message = (
                    "I'm sorry, I encountered an error while processing your request."
                )
                needs_approval = False
                result = {}

            # Save conversation to session
            await self._save_conversation_entry(
                session_id=session_id,
                user_message=chat_request.message,
                bot_response=response_message,
                request_type=result.get("request_type", "unknown"),
            )

            # Prepare metadata
            metadata = {
                "confidence_score": result.get("confidence_score"),
                "processing_time": result.get("processing_time"),
                "revision_count": result.get("revision_count", 0),
            }

            from src.Helpers.config import get_settings
            from src.Models.services.usage_metrics_service import record_chat_metric

            await record_chat_metric(
                self.session,
                user_id=student_unique_id,
                request_type=result.get("request_type", "unknown"),
                retrieval_mode=get_settings().RETRIEVAL_MODE,
                abstained=bool(result.get("abstained")),
                cited_sources=len(result.get("sources") or []),
                latency_ms=(time.perf_counter() - started) * 1000,
            )
            return ChatResponse(
                message=response_message,
                session_id=session_id,
                request_type=result.get("request_type", "unknown"),
                needs_approval=needs_approval,
                sources=result.get("sources") or [],
                abstained=bool(result.get("abstained")),
                metadata=metadata,
                timestamp=datetime.now(),
            )

        except Exception:
            logger.exception("Error processing chat message")
            return ChatResponse(
                message="I'm sorry, I encountered an error while processing your message. Please try again.",
                session_id=session_id,
                request_type="error",
                needs_approval=False,
                metadata={},
                timestamp=datetime.now(),
            )

    async def handle_approval_decision(
        self,
        approval_request: ApprovalRequest,
        current_unique_id: str = None,
        is_admin: bool = False,
    ) -> ApprovalResponse:
        """
        Handle human approval decision for roadmap generation.

        Args:
            approval_request: Approval decision from human reviewer

        Returns:
            ApprovalResponse: Response indicating approval processing status
        """
        session_id = approval_request.session_id
        owner = await self.session_manager.session_owner(session_id)
        if owner is None:
            raise ValueError("Unknown chat session")
        if not is_admin and owner != current_unique_id:
            raise PermissionError("Chat session belongs to another student")
        try:
            # Prepare thread configuration
            thread_config = {"configurable": {"thread_id": session_id}}

            # Create approval response state
            approval_state = {
                "roadmap_approved": approval_request.approved,
                "approval_feedback": approval_request.feedback or "",
                "approval_timestamp": datetime.now().isoformat(),
            }

            # Resume the graph execution with approval decision
            result = None
            try:
                await self.compiled_graph.aupdate_state(thread_config, approval_state)
                async for output in self.compiled_graph.astream(None, config=thread_config):
                    if output:
                        result = list(output.values())[-1]

                if approval_request.approved:
                    message = result.get(
                        "final_response", "Roadmap has been generated successfully."
                    )
                    status = "approved"
                else:
                    message = "Your request has been reviewed and cannot be processed at this time."
                    status = "denied"

                # Save the final response to session
                await self._save_conversation_entry(
                    session_id=session_id,
                    user_message=f"[APPROVAL: {'Approved' if approval_request.approved else 'Denied'}]",
                    bot_response=message,
                    request_type="approval_response",
                )

            except Exception:
                logger.exception("Graph resume error")
                message = "Error processing approval decision. Please try again."
                status = "error"

            return ApprovalResponse(
                session_id=session_id, status=status, message=message, timestamp=datetime.now()
            )

        except Exception as e:
            logger.error(f"Error handling approval decision: {e}")
            return ApprovalResponse(
                session_id=approval_request.session_id,
                status="error",
                message="Failed to process approval decision",
                timestamp=datetime.now(),
            )

    async def refresh_session(
        self, session_id: Optional[str], student_id, is_admin: bool = False
    ) -> SessionRefreshResponse:
        """
        Refresh or create a new chat session for the student.

        Args:
            session_id: Optional existing session ID to refresh
            student_id: ID of the student

        Returns:
            SessionRefreshResponse: Information about the refreshed session
        """
        # Refreshing wipes history, so it is owner-only (or admin).
        if session_id:
            owner = await self.session_manager.session_owner(session_id)
            if owner is not None and not is_admin and owner != str(student_id):
                raise PermissionError("Chat session belongs to another student")
        try:
            new_session_id = session_id or str(uuid.uuid4())
            await self.session_manager.create_session(new_session_id, str(student_id))

            # Clear any existing checkpoints for this session

            # Note: LangGraph MemorySaver doesn't have a direct clear method
            # The checkpoints will be overwritten on next execution

            logger.info(f"Session refreshed: {new_session_id} for student: {student_id}")

            return SessionRefreshResponse(
                session_id=new_session_id,
                status="refreshed",
                message="Chat session has been refreshed successfully.",
                timestamp=datetime.now(),
            )

        except Exception:
            logger.exception("Error refreshing session")
            return SessionRefreshResponse(
                session_id=session_id or "unknown",
                status="error",
                message="Failed to refresh chat session",
                timestamp=datetime.now(),
            )

    async def _save_conversation_entry(
        self, session_id: str, user_message: str, bot_response: str, request_type: str
    ) -> bool:
        """
        Save a conversation entry to the session.

        Args:
            session_id: Session ID
            user_message: User's message
            bot_response: Bot's response
            request_type: Type of request processed

        Returns:
            True if saved successfully, False otherwise
        """
        try:
            conversation_entry = {
                "user_message": user_message,
                "bot_response": bot_response,
                "request_type": request_type,
                "timestamp": datetime.now().isoformat(),
            }

            return await self.session_manager.add_message(session_id, conversation_entry)

        except Exception as e:
            logger.error(f"Error saving conversation entry: {e}")
            return False
