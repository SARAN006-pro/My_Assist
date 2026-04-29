"""
RAG Service - Retrieval Augmented Generation
"""

from typing import List, Dict, Any, Optional
import structlog

logger = structlog.get_logger(__name__)


class RAGService:
    """
    RAG service for knowledge retrieval.
    Uses vector similarity for relevant context.
    """

    def __init__(self):
        self.embeddings = {}  # In-memory for MVP
        self.knowledge_base: Dict[str, Dict[str, Any]] = {}
        self._initialize_default_knowledge()

    def _initialize_default_knowledge(self):
        """Initialize with default knowledge base."""
        self.knowledge_base = {
            "jarvis_capabilities": {
                "content": "JARVIS can help with: coding, file management, web search, system control, reminders, and general conversation. It supports multilingual input and output.",
                "category": "capabilities",
            },
            "privacy_info": {
                "content": "JARVIS prioritizes privacy with local processing options, encrypted storage, and configurable data retention. User data is never shared with third parties.",
                "category": "privacy",
            },
            "voice_commands": {
                "content": "Voice commands include: 'Hey JARVIS' for wake word, speak naturally for conversation, 'stop' to cancel, 'help' for assistance.",
                "category": "voice",
            },
        }

    async def query(
        self,
        query: str,
        user_id: str,
        max_results: int = 5,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Query knowledge base and return relevant results.
        """
        results = []

        # Simple keyword matching for MVP
        query_lower = query.lower()

        for kb_id, kb_data in self.knowledge_base.items():
            if category and kb_data.get("category") != category:
                continue

            content = kb_data["content"].lower()
            words = query_lower.split()

            # Calculate simple relevance score
            matches = sum(1 for word in words if word in content)
            if matches > 0:
                score = matches / len(words)
                results.append({
                    "id": kb_id,
                    "content": kb_data["content"],
                    "score": score,
                    "category": kb_data.get("category", "general"),
                })

        # Sort by score
        results.sort(key=lambda x: x["score"], reverse=True)

        return results[:max_results]

    async def add_knowledge(
        self,
        user_id: str,
        content: str,
        category: str = "user",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add new knowledge entry."""
        entry_id = f"user_{user_id}_{len(self.knowledge_base)}"
        self.knowledge_base[entry_id] = {
            "content": content,
            "category": category,
            "metadata": metadata or {},
            "user_id": user_id,
        }
        return entry_id

    async def delete_knowledge(self, entry_id: str, user_id: str) -> bool:
        """Delete a knowledge entry."""
        if entry_id in self.knowledge_base:
            if self.knowledge_base[entry_id].get("user_id") == user_id:
                del self.knowledge_base[entry_id]
                return True
        return False

    async def get_knowledge_stats(self, user_id: str) -> Dict[str, Any]:
        """Get knowledge base statistics."""
        user_entries = [
            v for v in self.knowledge_base.values()
            if v.get("user_id") == user_id
        ]
        return {
            "total_entries": len(self.knowledge_base),
            "user_entries": len(user_entries),
            "categories": list(set(v.get("category") for v in self.knowledge_base.values())),
        }
