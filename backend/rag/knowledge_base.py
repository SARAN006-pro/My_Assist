"""
Knowledge Base - RAG knowledge management
"""

from typing import List, Dict, Any, Optional
import json
from pathlib import Path
import structlog

logger = structlog.get_logger(__name__)


class KnowledgeBase:
    """
    Knowledge base for RAG with document ingestion and retrieval.
    """

    def __init__(self, config: "Config"):
        self.config = config
        self.documents: Dict[str, Dict[str, Any]] = {}
        self.knowledge_path = Path(config.rag.knowledge_base_path)
        self.knowledge_path.mkdir(parents=True, exist_ok=True)
        self._load_knowledge()

    def _load_knowledge(self) -> None:
        """Load knowledge from disk."""
        index_file = self.knowledge_path / "index.json"
        if index_file.exists():
            with open(index_file) as f:
                self.documents = json.load(f)

    def _save_knowledge(self) -> None:
        """Save knowledge to disk."""
        index_file = self.knowledge_path / "index.json"
        with open(index_file, "w") as f:
            json.dump(self.documents, f, indent=2)

    async def initialize(self) -> None:
        """Initialize knowledge base."""
        logger.info("Knowledge base initialized", docs=len(self.documents))

    async def query(
        self,
        query: str,
        max_results: int = 5,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Query knowledge base."""
        results = []
        query_lower = query.lower()

        for id, doc in self.documents.items():
            if category and doc.get("category") != category:
                continue

            content = doc["content"].lower()
            words = query_lower.split()

            # Simple relevance scoring
            matches = sum(1 for w in words if w in content)
            if matches > 0:
                score = matches / len(words)
                results.append({
                    "id": id,
                    "content": doc["content"],
                    "category": doc.get("category", "general"),
                    "score": score,
                    "metadata": doc.get("metadata", {}),
                })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:max_results]

    async def add_document(
        self,
        content: str,
        category: str = "general",
        metadata: Optional[Dict[str, Any]] = None,
        doc_id: Optional[str] = None,
    ) -> str:
        """Add a document to knowledge base."""
        import uuid
        id = doc_id or str(uuid.uuid4())

        self.documents[id] = {
            "content": content,
            "category": category,
            "metadata": metadata or {},
        }

        self._save_knowledge()
        return id

    async def delete_document(self, id: str) -> bool:
        """Delete a document."""
        if id in self.documents:
            del self.documents[id]
            self._save_knowledge()
            return True
        return False

    async def get_stats(self) -> Dict[str, Any]:
        """Get knowledge base statistics."""
        categories = {}
        for doc in self.documents.values():
            cat = doc.get("category", "unknown")
            categories[cat] = categories.get(cat, 0) + 1

        return {
            "total_documents": len(self.documents),
            "categories": categories,
        }
