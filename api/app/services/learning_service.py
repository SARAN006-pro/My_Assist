"""
Learning Service - Continuous learning from user interactions
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)


class LearningService:
    """
    Service for continuous learning from user feedback and interactions.
    Tracks patterns and improves over time.
    """

    def __init__(self):
        self.feedback_history: List[Dict[str, Any]] = []
        self.preference_weights: Dict[str, float] = {}
        self.intent_patterns: Dict[str, List[str]] = {}
        self.max_history = 1000

    async def record_interaction(
        self,
        user_id: str,
        message: str,
        response: str,
        intent: Dict[str, Any],
    ) -> None:
        """Record an interaction for learning."""
        entry = {
            "user_id": user_id,
            "message": message,
            "response": response,
            "intent": intent.get("intent"),
            "confidence": intent.get("confidence", 0.0),
            "timestamp": datetime.utcnow().isoformat(),
        }

        self.feedback_history.append(entry)

        # Trim history
        if len(self.feedback_history) > self.max_history:
            self.feedback_history = self.feedback_history[-self.max_history:]

        # Update pattern weights
        self._update_pattern_weights(intent)

        logger.debug("Interaction recorded", user_id=user_id, intent=intent.get("intent"))

    async def record_feedback(
        self,
        user_id: str,
        message_id: str,
        feedback_type: str,
        content: Optional[str] = None,
    ) -> None:
        """Record explicit user feedback."""
        entry = {
            "user_id": user_id,
            "message_id": message_id,
            "feedback_type": feedback_type,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
        }

        self.feedback_history.append(entry)

        # Update preference weights based on feedback
        if feedback_type == "thumbs_up":
            self._adjust_weight(message_id, +0.1)
        elif feedback_type == "thumbs_down":
            self._adjust_weight(message_id, -0.1)

    def _update_pattern_weights(self, intent: Dict[str, Any]) -> None:
        """Update internal pattern weights based on usage."""
        intent_type = intent.get("intent", "unknown")
        if intent_type not in self.intent_patterns:
            self.intent_patterns[intent_type] = []
        self.intent_patterns[intent_type].append(datetime.utcnow().isoformat())

    def _adjust_weight(self, message_id: str, delta: float) -> None:
        """Adjust response weight based on feedback."""
        key = f"msg_{message_id}"
        current = self.preference_weights.get(key, 0.5)
        self.preference_weights[key] = max(0.0, min(1.0, current + delta))

    async def get_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get learned user preferences."""
        # Analyze feedback history
        user_feedback = [
            e for e in self.feedback_history
            if e.get("user_id") == user_id and e.get("feedback_type")
        ]

        if not user_feedback:
            return {
                "preferred_response_length": "medium",
                "preferred_complexity": "balanced",
                "topics_of_interest": [],
            }

        # Calculate preferences from feedback
        thumbs_up = sum(1 for e in user_feedback if e.get("feedback_type") == "thumbs_up")
        thumbs_down = sum(1 for e in user_feedback if e.get("feedback_type") == "thumbs_down")

        return {
            "preferred_response_length": "detailed" if thumbs_up > thumbs_down else "concise",
            "preferred_complexity": "advanced" if thumbs_up > thumbs_down else "simple",
            "topics_of_interest": self._extract_topics(user_id),
            "feedback_score": thumbs_up / (thumbs_up + thumbs_down) if (thumbs_up + thumbs_down) > 0 else 0.5,
        }

    def _extract_topics(self, user_id: str) -> List[str]:
        """Extract topics of interest from user history."""
        # Placeholder for topic extraction
        return []

    async def get_learning_stats(self) -> Dict[str, Any]:
        """Get learning system statistics."""
        return {
            "total_interactions": len(self.feedback_history),
            "unique_users": len(set(e.get("user_id") for e in self.feedback_history if e.get("user_id"))),
            "intent_patterns": {k: len(v) for k, v in self.intent_patterns.items()},
        }
