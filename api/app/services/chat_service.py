"""
Chat Service - Core conversation processing
"""

from typing import List, Dict, Any, Optional, AsyncIterator
import structlog
import uuid
from datetime import datetime

from app.services.groq_service import GroqService
from app.services.intent_service import IntentService
from app.services.rag_service import RAGService
from app.services.learning_service import LearningService

logger = structlog.get_logger(__name__)


class ChatService:
    """
    Main chat processing service with:
    - Intent classification
    - RAG for knowledge retrieval
    - Response generation
    - Learning from feedback
    """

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
        model: str = "llama-3.1-8b-instant",
        temperature: float = 0.7,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Process a chat message and return response.
        """
        # Get user message
        user_message = messages[-1]["content"] if messages else ""

        # Step 1: Classify intent
        intent_data = await self.intent.classify(user_message)

        # Step 2: Retrieve relevant knowledge
        knowledge_results = await self.rag.query(
            query=user_message,
            user_id=user_id,
            max_results=5,
        )

        # Step 3: Build context with retrieved knowledge
        system_message = self._build_system_message(
            user_id=user_id,
            knowledge=knowledge_results,
            intent=intent_data,
        )

        # Step 4: Generate response
        response = await self.groq.generate(
            messages=messages,
            system_message=system_message,
            model=model,
            temperature=temperature,
        )

        # Step 5: Learn from interaction
        await self.learning.record_interaction(
            user_id=user_id,
            message=user_message,
            response=response["content"],
            intent=intent_data,
        )

        # Return with metadata
        return {
            "content": response["content"],
            "usage": response.get("usage", {}),
            "intent": intent_data,
            "confidence": intent_data.get("confidence", 0.5),
            "knowledge_used": len(knowledge_results),
        }

    async def stream_process(
        self,
        messages: List[Dict[str, str]],
        user_id: str,
        model: str = "llama-3.1-8b-instant",
        **kwargs,
    ) -> AsyncIterator[str]:
        """
        Stream chat response for real-time display.
        """
        async for chunk in self.groq.stream_generate(messages, model=model):
            yield chunk

    async def classify_intent(self, text: str) -> Dict[str, Any]:
        """Classify user intent."""
        return await self.intent.classify(text)

    def _build_system_message(
        self,
        user_id: str,
        knowledge: List[Dict[str, Any]],
        intent: Dict[str, Any],
    ) -> str:
        """Build system message with context."""
        parts = [
            "You are JARVIS, an advanced AI assistant with the following capabilities:",
            "- Multilingual conversation support",
            "- Code analysis, generation, and learning",
            "- File and document management",
            "- Web search and information retrieval",
            "- System control and automation",
            "- Voice interaction with speech synthesis",
            "- Privacy-first design with local processing options",
        ]

        # Add knowledge context
        if knowledge:
            parts.append("\nRelevant knowledge:")
            for k in knowledge[:3]:
                parts.append(f"- {k['content'][:200]}...")

        # Add intent context
        if intent.get("entities"):
            parts.append(f"\nDetected entities: {intent['entities']}")

        parts.append(f"\nCurrent time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return "\n".join(parts)

    async def get_conversations(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get user's conversation list."""
        # This would query the database
        return []

    async def get_conversation(self, conversation_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific conversation."""
        return None

    async def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        """Delete a conversation."""
        return True
