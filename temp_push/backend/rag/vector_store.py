"""
Vector Store - Vector database for embeddings
"""

from typing import List, Dict, Any, Optional
import numpy as np
import structlog

logger = structlog.get_logger(__name__)


class VectorStore:
    """
    Simple vector store for embeddings.
    Uses in-memory storage with optional persistence.
    """

    def __init__(self, config: "Config"):
        self.config = config
        self.vectors: Dict[str, np.ndarray] = {}
        self.metadata: Dict[str, Dict[str, Any]] = {}

    async def add(self, id: str, vector: np.ndarray, metadata: Dict[str, Any]) -> None:
        """Add a vector to the store."""
        self.vectors[id] = vector
        self.metadata[id] = metadata

    async def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Search for similar vectors."""
        results = []

        for id, vector in self.vectors.items():
            # Cosine similarity
            similarity = np.dot(query_vector, vector) / (
                np.linalg.norm(query_vector) * np.linalg.norm(vector) + 1e-8
            )

            # Apply filters
            if filters:
                match = all(
                    self.metadata[id].get(k) == v
                    for k, v in filters.items()
                )
                if not match:
                    continue

            results.append({
                "id": id,
                "score": float(similarity),
                "metadata": self.metadata[id],
            })

        # Sort by score
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    async def delete(self, id: str) -> None:
        """Delete a vector."""
        if id in self.vectors:
            del self.vectors[id]
            del self.metadata[id]

    async def get(self, id: str) -> Optional[Dict[str, Any]]:
        """Get a vector by ID."""
        if id in self.vectors:
            return {
                "id": id,
                "vector": self.vectors[id],
                "metadata": self.metadata[id],
            }
        return None
