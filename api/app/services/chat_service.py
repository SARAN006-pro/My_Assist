"""
Chat Service - Core conversation processing with DB persistence
"""

from typing import List, Dict, Any, Optional, AsyncIterator
from datetime import datetime
import uuid
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.services.groq_service import GroqService
from app.services.intent_service import IntentService
from app.services.rag_service import RAGService
from app.services.learning_service import LearningService
from app.core.database import Conversation, Message

logger = structlog.get_logger(__name__)


class ChatService:
    def __init__(self):
        self.groq = GroqService()
        self.intent = IntentService()
        self.rag = RAGService()
        self.learning = LearningService()

    async def process(
        self,
        messages: List[Dict[str, str]],
        user_id: str,
        conversation_id: str,
        model: str = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        db: Optional[AsyncSession] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        user_message = messages[-1]["content"] if messages else ""

        # Classify intent
        intent_data = await self.intent.classify(user_message)

        # Load full conversation history from DB so context is never lost
        history: List[Dict[str, str]] = []
        if db and conversation_id:
            history = await self._load_history(db, conversation_id)

        # Merge DB history with incoming messages (deduplicate by using DB as source of truth)
        # If history exists, use it; otherwise use what the client sent
        if history:
            # Append the new user message (last in incoming messages)
            full_messages = history + [{"role": "user", "content": user_message}]
        else:
            full_messages = messages

        # Retrieve relevant knowledge
        knowledge_results = await self.rag.query(
            query=user_message,
            user_id=user_id,
            max_results=3,
        )

        # Build system prompt
        system_message = self._build_system_message(knowledge_results, intent_data)

        # Generate response via Groq — no artificial token cap
        start = datetime.utcnow()
        response = await self.groq.generate(
            messages=full_messages,
            system_message=system_message,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,  # None = use model's full output limit
            enable_web_search=True,
        )
        latency_ms = (datetime.utcnow() - start).total_seconds() * 1000

        # Persist to DB
        if db:
            await self._persist(
                db=db,
                user_id=user_id,
                conversation_id=conversation_id,
                user_message=user_message,
                assistant_content=response["content"],
                intent_data=intent_data,
                usage=response.get("usage", {}),
                latency_ms=latency_ms,
            )

        await self.learning.record_interaction(
            user_id=user_id,
            message=user_message,
            response=response["content"],
            intent=intent_data,
        )

        return {
            "content": response["content"],
            "usage": response.get("usage", {}),
            "intent": intent_data,
            "confidence": intent_data.get("confidence", 0.5),
            "latency_ms": latency_ms,
            "web_search_used": response.get("web_search_used", False),
        }

    async def stream_process(
        self,
        messages: List[Dict[str, str]],
        user_id: str,
        model: str = None,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> AsyncIterator[str]:
        async for chunk in self.groq.stream_generate(
            messages, model=model, max_tokens=max_tokens
        ):
            yield chunk

    async def classify_intent(self, text: str) -> Dict[str, Any]:
        return await self.intent.classify(text)

    # ── DB helpers ────────────────────────────────────────────────────────────

    async def _persist(
        self,
        db: AsyncSession,
        user_id: str,
        conversation_id: str,
        user_message: str,
        assistant_content: str,
        intent_data: Dict,
        usage: Dict,
        latency_ms: float,
    ):
        """Ensure conversation exists and save both messages."""
        # Upsert conversation
        result = await db.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        conv = result.scalar_one_or_none()
        if not conv:
            # Generate title from first message (truncated)
            title = user_message[:60] + ("..." if len(user_message) > 60 else "")
            conv = Conversation(
                id=conversation_id,
                user_id=user_id,
                title=title,
            )
            db.add(conv)
        else:
            conv.updated_at = datetime.utcnow()

        total_tokens = usage.get("total_tokens", 0)

        # User message
        db.add(Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            user_id=user_id,
            role="user",
            content=user_message,
            intent=intent_data,
            confidence=intent_data.get("confidence", 0.0),
        ))

        # Assistant message
        db.add(Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            user_id=user_id,
            role="assistant",
            content=assistant_content,
            tokens_used=total_tokens,
            latency_ms=latency_ms,
        ))

        await db.flush()

    async def get_conversations(
        self, user_id: str, limit: int = 50, db: Optional[AsyncSession] = None
    ) -> List[Dict[str, Any]]:
        if not db:
            return []
        result = await db.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id, Conversation.is_archived == False)
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
        )
        convs = result.scalars().all()
        return [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
            }
            for c in convs
        ]

    async def get_conversation(
        self, conversation_id: str, user_id: str, db: Optional[AsyncSession] = None
    ) -> Optional[Dict[str, Any]]:
        if not db:
            return None
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        conv = result.scalar_one_or_none()
        if not conv:
            return None

        msgs_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        messages = msgs_result.scalars().all()

        return {
            "id": conv.id,
            "title": conv.title,
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat(),
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at.isoformat(),
                }
                for m in messages
            ],
        }

    async def delete_conversation(
        self, conversation_id: str, user_id: str, db: Optional[AsyncSession] = None
    ) -> bool:
        if not db:
            return False
        await db.execute(
            delete(Message).where(Message.conversation_id == conversation_id)
        )
        await db.execute(
            delete(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        await db.flush()
        return True

    async def _load_history(
        self, db: AsyncSession, conversation_id: str
    ) -> List[Dict[str, str]]:
        """Load previous messages from DB for full context continuity."""
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        msgs = result.scalars().all()
        return [{"role": m.role, "content": m.content} for m in msgs]

    def _build_system_message(
        self,
        knowledge: List[Dict[str, Any]],
        intent: Dict[str, Any],
    ) -> str:
        parts = [
            "You are JARVIS, an advanced AI assistant. You are helpful, thorough, and accurate.",
            "You have access to web search — use it automatically for any question requiring current information, news, prices, weather, documentation, or recent events.",
            "For coding tasks: provide complete, working code with explanations.",
            "For research tasks: be comprehensive and cite sources when available.",
            "Never truncate your response — always complete your full answer.",
            "Capabilities: coding, research, file management, web search, system control, reminders, data analysis.",
        ]
        if knowledge:
            parts.append("\nRelevant context from knowledge base:")
            for k in knowledge[:3]:
                parts.append(f"- {k['content'][:300]}")
        parts.append(f"\nCurrent UTC time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}")
        return "\n".join(parts)
