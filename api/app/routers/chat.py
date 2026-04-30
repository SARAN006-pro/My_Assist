"""
Chat Router - Main conversational API
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
import structlog

from app.core.database import get_db
from app.services.chat_service import ChatService
from app.core.auth import get_current_user

logger = structlog.get_logger(__name__)
router = APIRouter()

chat_service = ChatService()


# ── Schemas ───────────────────────────────────────────────────────────────────

class MessageIn(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[MessageIn]
    conversation_id: Optional[str] = None
    model: str = "llama-3.3-70b-versatile"
    temperature: float = 0.7
    max_tokens: Optional[int] = None  # None = use model's full output limit
    stream: bool = False


class ChatResponse(BaseModel):
    id: str
    conversation_id: str
    message: Dict[str, Any]
    usage: Dict[str, Any]
    latency_ms: float
    intent: Optional[Dict[str, Any]] = None
    confidence: float = 0.0
    web_search_used: bool = False


class IntentRequest(BaseModel):
    text: str


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    conversation_id = request.conversation_id or str(uuid.uuid4())

    try:
        response = await chat_service.process(
            messages=[m.dict() for m in request.messages],
            user_id=user_id,
            conversation_id=conversation_id,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,  # None = no cap
            db=db,
        )
    except Exception as e:
        logger.error("Chat failed", error=str(e), user_id=user_id)
        raise HTTPException(status_code=500, detail=str(e))

    return ChatResponse(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        message={"role": "assistant", "content": response["content"]},
        usage=response.get("usage", {}),
        latency_ms=response.get("latency_ms", 0.0),
        intent=response.get("intent"),
        confidence=response.get("confidence", 0.0),
        web_search_used=response.get("web_search_used", False),
    )


@router.post("/stream")
async def stream_chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    async def generate():
        async for chunk in chat_service.stream_process(
            messages=[m.dict() for m in request.messages],
            user_id=user_id,
            model=request.model,
            max_tokens=request.max_tokens,
        ):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/intent")
async def classify_intent(
    request: IntentRequest,
    user_id: str = Depends(get_current_user),
):
    return await chat_service.classify_intent(request.text)


@router.get("/conversations")
async def list_conversations(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    conversations = await chat_service.get_conversations(user_id, limit, db=db)
    return {"conversations": conversations}


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    conversation = await chat_service.get_conversation(conversation_id, user_id, db=db)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    await chat_service.delete_conversation(conversation_id, user_id, db=db)
    return {"status": "deleted"}
