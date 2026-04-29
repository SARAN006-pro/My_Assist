"""
Feedback Learner - Continuous learning from user interactions
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass, field
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class FeedbackEntry:
    """Single feedback entry."""
    user_id: str
    message: str
    response: str
    feedback_type: str  # thumbs_up, thumbs_down, correction
    quality_score: float
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


class FeedbackLearner:
    """
    Learns from user feedback to improve responses.
    Stores feedback history and adjusts response weights.
    """

    def __init__(self, config: "Config"):
        self.config = config
        self.feedback_history: List[FeedbackEntry] = []
        self.response_scores: Dict[str, float] = {}
        self.user_preferences: Dict[str, Any] = {}
        self.max_history = 1000

    async def initialize(self) -> None:
        """Initialize the learner."""
        logger.info("Feedback learner initialized")

    async def record_interaction(
        self,
        user_input: str,
        intent: Dict[str, Any],
        response: str,
        confidence: float,
        verified: bool = False,
    ) -> None:
        """Record an interaction for learning."""
        # Store interaction hash for later feedback association
        interaction_hash = hash((user_input, intent.get("intent", "")))

        logger.debug(
            "Interaction recorded",
            intent=intent.get("intent"),
            confidence=confidence,
        )

    async def record_feedback(
        self,
        user_id: str,
        interaction_id: str,
        feedback_type: str,
        quality_score: float,
        correction: Optional[str] = None,
    ) -> None:
        """Record explicit user feedback."""
        entry = FeedbackEntry(
            user_id=user_id,
            message="",  # Would retrieve from storage
            response="",
            feedback_type=feedback_type,
            quality_score=quality_score,
            timestamp=datetime.now(),
            metadata={"correction": correction} if correction else {},
        )

        self.feedback_history.append(entry)

        # Update response scores
        if interaction_id:
            current = self.response_scores.get(interaction_id, 0.5)
            delta = 0.1 if feedback_type == "thumbs_up" else -0.1
            self.response_scores[interaction_id] = max(0.0, min(1.0, current + delta))

        # Trim history
        if len(self.feedback_history) > self.max_history:
            self.feedback_history = self.feedback_history[-self.max_history:]

        # Update user preferences
        self._update_preferences(user_id, feedback_type, quality_score)

        logger.info(
            "Feedback recorded",
            user_id=user_id,
            feedback_type=feedback_type,
            quality_score=quality_score,
        )

    def _update_preferences(
        self,
        user_id: str,
        feedback_type: str,
        quality_score: float,
    ) -> None:
        """Update learned user preferences."""
        if user_id not in self.user_preferences:
            self.user_preferences[user_id] = {
                "response_length": [],
                "complexity": [],
                "topics": [],
            }

        prefs = self.user_preferences[user_id]

        if feedback_type == "thumbs_up":
            prefs["response_length"].append(quality_score)
            prefs["complexity"].append(quality_score)

    async def get_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get learned preferences for a user."""
        if user_id not in self.user_preferences:
            return {
                "preferred_response_length": "medium",
                "preferred_complexity": "balanced",
                "topics_of_interest": [],
            }

        prefs = self.user_preferences[user_id]

        # Analyze preferences
        avg_length = sum(prefs.get("response_length", [])) / max(1, len(prefs["response_length"]))
        avg_complexity = sum(prefs.get("complexity", [])) / max(1, len(prefs["complexity"]))

        return {
            "preferred_response_length": "detailed" if avg_length > 0.7 else "concise",
            "preferred_complexity": "advanced" if avg_complexity > 0.7 else "simple",
            "topics_of_interest": prefs.get("topics", []),
        }

    async def adjust_response(
        self,
        base_response: str,
        user_id: str,
        context: Dict[str, Any],
    ) -> str:
        """Adjust response based on learned preferences."""
        prefs = await self.get_preferences(user_id)

        # Could modify response length, complexity, etc.
        # For now, return base response
        return base_response

    async def get_stats(self) -> Dict[str, Any]:
        """Get learning statistics."""
        return {
            "total_feedback": len(self.feedback_history),
            "thumbs_up": sum(1 for f in self.feedback_history if f.feedback_type == "thumbs_up"),
            "thumbs_down": sum(1 for f in self.feedback_history if f.feedback_type == "thumbs_down"),
            "users_with_preferences": len(self.user_preferences),
        }
