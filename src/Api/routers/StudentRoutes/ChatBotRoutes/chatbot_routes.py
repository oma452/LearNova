"""
Chatbot API Routes

FastAPI routes for chatbot-related operations including:
- Chat interaction
- Human-in-the-loop approval
- Session management
"""

import logging
import re

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.Api.dependencies import RoleChecker, get_current_user, get_db_session
from src.Api.Schemes.chatbot_schemes import (
    ApprovalRequest,
    ApprovalResponse,
    ChatRequest,
    ChatResponse,
    SessionRefreshRequest,
    SessionRefreshResponse,
)
from src.Chatbot.MCP.Servers.lesson_retrieval_server import LessonRetrievalServer
from src.Controllers.chatbot_controller import ChatbotController
from src.Enums.user_type_enums import UserTypeEnum

logger = logging.getLogger(__name__)


# Create router with prefix and tags
router = APIRouter(
    prefix="/api/v1/students/chatbot",
    tags=["Chatbot"],
    responses={
        401: {"description": "Unauthorized - Invalid or missing authentication"},
        403: {"description": "Forbidden - Insufficient permissions"},
        500: {"description": "Internal Server Error"},
    },
)

student_admin_checker = RoleChecker(
    allowed_roles=[UserTypeEnum.STUDENT.value, UserTypeEnum.ADMIN.value]
)


@router.post("/chat", response_model=ChatResponse)
async def chat_with_bot(
    request: ChatRequest,
    current_user=Depends(get_current_user),
    _: bool = Depends(student_admin_checker),
    db_session: AsyncSession = Depends(get_db_session),
    request_obj: Request = None,
) -> ChatResponse:
    """
    Main chat endpoint for student-bot interaction.

    Handles lesson questions, roadmap requests, and general queries.
    Supports human-in-the-loop approval for complex responses.
    """
    try:
        # Initialize shared resources for MCP server
        lesson_retrieval_server = LessonRetrievalServer(
            llm_client=request_obj.app.embedding_client,
            vectordb_client=request_obj.app.vectordb_client,
            session_factory=request_obj.app.state.db_session_factory,
        )

        # Initialize chatbot controller
        controller = ChatbotController(
            session=db_session,
            llm_provider=request_obj.app.generation_client,
            redis_client=request_obj.app.state.redis,
            mcp_server=lesson_retrieval_server,
            checkpointer=getattr(request_obj.app.state, "checkpointer", None),
        )

        # Process the chat message
        result = await controller.process_chat_message(
            chat_request=request,
            student_unique_id=current_user["unique_id"],  # Pass unique_id as string
        )

        return result
    except PermissionError:
        raise HTTPException(status_code=403, detail="Chat session belongs to another student")
    except Exception:
        logger.exception("Chat endpoint error")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process chat message",
        )


@router.post("/approve", response_model=ApprovalResponse)
async def handle_approval(
    approval_request: ApprovalRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
    _: bool = Depends(student_admin_checker),
    db_session: AsyncSession = Depends(get_db_session),
):
    """
    Handle human-in-the-loop approval decisions for roadmap generation.

    This endpoint is used to approve or deny roadmap generation requests
    that require human review. It resumes the interrupted chatbot workflow
    with the approval decision.

    Args:
        approval_request: Approval decision with session ID and feedback

    Returns:
        ApprovalResponse: Status of approval processing
    """
    try:
        # Create MCP server with shared resources from app state
        mcp_server = LessonRetrievalServer(
            llm_client=request.app.embedding_client,
            vectordb_client=request.app.vectordb_client,
            session_factory=request.app.state.db_session_factory,
        )

        # Create chatbot controller from request state
        controller = ChatbotController(
            session=db_session,
            llm_provider=request.app.generation_client,
            redis_client=request.app.state.redis,
            mcp_server=mcp_server,
            checkpointer=getattr(request.app.state, "checkpointer", None),
        )

        return await controller.handle_approval_decision(
            approval_request=approval_request,
            current_unique_id=current_user["unique_id"],
            is_admin=current_user.get("user_type") == UserTypeEnum.ADMIN.value,
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="Chat session belongs to another student")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process approval decision",
        )


@router.post("/session/refresh", response_model=SessionRefreshResponse)
async def refresh_chat_session(
    refresh_request: SessionRefreshRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
    _: bool = Depends(student_admin_checker),
    db_session: AsyncSession = Depends(get_db_session),
):
    """
    Refresh or reset a chat session.

    This endpoint allows users to:
    - Start a new chat session
    - Reset an existing session to clear conversation history
    - Clear any pending approvals or interrupts

    Args:
        refresh_request: Optional session ID to refresh

    Returns:
        SessionRefreshResponse: Information about the refreshed session
    """
    try:
        student_id = current_user["unique_id"]

        # Create MCP server with shared resources from app state
        mcp_server = LessonRetrievalServer(
            llm_client=request.app.embedding_client,
            vectordb_client=request.app.vectordb_client,
            session_factory=request.app.state.db_session_factory,
        )

        # Create chatbot controller from request state
        controller = ChatbotController(
            session=db_session,
            llm_provider=request.app.generation_client,
            redis_client=request.app.state.redis,
            mcp_server=mcp_server,
            checkpointer=getattr(request.app.state, "checkpointer", None),
        )

        # Refresh the session
        return await controller.refresh_session(
            session_id=refresh_request.session_id,
            student_id=student_id,
            is_admin=current_user.get("user_type") == UserTypeEnum.ADMIN.value,
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="Chat session belongs to another student")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to refresh chat session",
        )


@router.post("/roadmap/{session_id}/approve", response_model=ApprovalResponse)
async def approve_roadmap(
    session_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    _: bool = Depends(student_admin_checker),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Approve a pending roadmap; resumes the interrupted graph by session_id."""
    return await _roadmap_decision(session_id, True, request, db_session, current_user)


@router.post("/roadmap/{session_id}/deny", response_model=ApprovalResponse)
async def deny_roadmap(
    session_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    _: bool = Depends(student_admin_checker),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Deny a pending roadmap; resumes the interrupted graph by session_id."""
    return await _roadmap_decision(session_id, False, request, db_session, current_user)


async def _roadmap_decision(session_id, approved, request, db_session, current_user):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", session_id or ""):
        raise HTTPException(status_code=422, detail="Invalid session_id")
    mcp_server = LessonRetrievalServer(
        llm_client=request.app.embedding_client,
        vectordb_client=request.app.vectordb_client,
        session_factory=request.app.state.db_session_factory,
    )
    controller = ChatbotController(
        session=db_session,
        llm_provider=request.app.generation_client,
        redis_client=request.app.state.redis,
        mcp_server=mcp_server,
        checkpointer=getattr(request.app.state, "checkpointer", None),
    )
    try:
        return await controller.handle_approval_decision(
            approval_request=ApprovalRequest(session_id=session_id, approved=approved),
            current_unique_id=current_user["unique_id"],
            is_admin=current_user.get("user_type") == UserTypeEnum.ADMIN.value,
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="Chat session belongs to another student")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
