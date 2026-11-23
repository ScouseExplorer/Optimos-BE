"""Chat routes for user chat interactions."""

from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.auth.dependencies import get_current_active_user
from app.models.user import User
from app.schemas.chat import ChatCreate, ChatResponse, ChatHistory
from app.services.chat_service import ChatService
from app.services.ai.ai_orchestrator import AIOrchestrator
from app.services.workspace_service import scoped_request_id, workspace_context

router = APIRouter(prefix="/api/chats", tags=["chats"])


@router.post("", response_model=ChatResponse)
async def send_message(
    chat_input: ChatCreate,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    context: tuple[int, int | None] = Depends(workspace_context),
):
    """Send a message to AI chatbot and get response."""
    request_id = scoped_request_id(idempotency_key or str(uuid4()), context[1])
    return AIOrchestrator.generate_post_idea(
        db=db,
        user_id=context[0],
        prompt=chat_input.user_message,
        request_id=request_id,
    )


@router.get("", response_model=ChatHistory)
async def get_chats(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    context: tuple[int, int | None] = Depends(workspace_context),
):
    """Get user's chat history."""
    chats, total = ChatService.get_chat_history(db, context[0], limit, offset)
    return ChatHistory(
        chats=chats,
        total=total,
        limit=limit,
        offset=offset
    )


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(
    chat_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    context: tuple[int, int | None] = Depends(workspace_context),
):
    """Delete a specific chat message."""
    success = ChatService.delete_chat(db, chat_id, context[0])
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat not found"
        )
    return None


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_all_chats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    context: tuple[int, int | None] = Depends(workspace_context),
):
    """Delete all user chats."""
    ChatService.delete_all_chats(db, context[0])
    return None
