"""
Chat Router - Main conversational API
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
import structlog

from app.core.database import get_db
from app.services.chat_service import ChatService
from app.services.groq_service import GroqService
from app.core.auth import get_current_user

logger = structlog.get_logger(__name__)
router = APIRouter()


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[Message]
    conversation_id: Optional[str] = None
    model: str = "llama-3.1-8b-instant"
    temperature: float = 0.7
    max_tokens: int = 4096
    stream: bool = False


class ChatResponse(BaseModel):
    id: str
    conversation_id: str
    message: Dict[str, Any]
    usage: Dict[str, int]
    latency_ms: float
    intent: Optional[Dict[str, Any]] = None
    confidence: float = 0.0


class IntentRequest(BaseModel):
    text: str


class IntentResponse(BaseModel):
    intent: str
    confidence: float
    entities: Dict[str, Any]
    suggested_actions: List[str]


# Initialize services
chat_service = ChatService()
groq_service = GroqService()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    """
    Main chat endpoint - processes user messages and returns assistant responses.
    """
    start_time = datetime.now()

    # Create or get conversation
    conversation_id = request.conversation_id or str(uuid.uuid4())

    try:
        # Process through chat service
        response = await chat_service.process(
            messages=[m.dict() for m in request.messages],
            user_id=user_id,
            conversation_id=conversation_id,
            model=request.model,
            temperature=request.temperature,
        )

        latency_ms = (datetime.now() - start_time).total_seconds() * 1000

        return ChatResponse(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            message={
                "role": "assistant",
                "content": response["content"],
            },
            usage=response.get("usage", {}),
            latency_ms=latency_ms,
            intent=response.get("intent"),
            confidence=response.get("confidence", 0.0),
        )

    except Exception as e:
        logger.error("Chat processing failed", error=str(e), user_id=user_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/intent")
async def classify_intent(
    request: IntentRequest,
    user_id: str = Depends(get_current_user),
):
    """
    Classify user intent from text.
    """
    intent_data = await chat_service.classify_intent(request.text)
    return IntentResponse(**intent_data)


@router.post("/stream")
async def stream_chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    """
    Streaming chat endpoint for real-time responses.
    """
    # This would use SSE for streaming
    async def generate():
        async for chunk in chat_service.stream_process(
            messages=[m.dict() for m in request.messages],
            user_id=user_id,
            model=request.model,
        ):
            yield f"data: {chunk}\n\n"

    from fastapi.responses import StreamingResponse
    return StreamingResponse(generate(), media_type="text/event-stream")


@router.get("/conversations")
async def list_conversations(
    limit: int = 50,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    """
    List user's conversation history.
    """
    conversations = await chat_service.get_conversations(user_id, limit)
    return {"conversations": conversations}


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    """
    Get a specific conversation with all messages.
    """
    conversation = await chat_service.get_conversation(conversation_id, user_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    """
    Delete a conversation.
    """
    await chat_service.delete_conversation(conversation_id, user_id)
    return {"status": "deleted"}
