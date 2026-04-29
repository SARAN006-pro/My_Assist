"""
Intent Classifier - ML-based intent classification
Uses pre-trained models for NLU tasks.
"""

from typing import Dict, Any, List, Optional
import structlog

logger = structlog.get_logger(__name__)


class IntentClassifier:
    """
    Intent classification using transformer models.
    Falls back to rule-based for MVP.
    """

    def __init__(self, config: "Config"):
        self.config = config
        self.model = None
        self.labels = [
            "greeting",
            "file_read",
            "file_write",
            "code",
            "web_search",
            "system",
            "reminder",
            "question",
            "general",
        ]

    async def load_model(self) -> None:
        """Load the intent classification model."""
        # For MVP, use rule-based approach
        # Full implementation would load a transformer model
        logger.info("Intent classifier initialized (rule-based)")

    async def classify(self, text: str) -> Dict[str, Any]:
        """
        Classify user intent from text.
        Returns intent type, confidence, entities, and actions.
        """
        text_lower = text.lower()

        # Pattern matching for intents
        patterns = {
            "greeting": ["hello", "hi", "hey", "good morning", "good evening"],
            "file_read": ["read", "open", "show", "view", "find", "search for", "where is", "list"],
            "file_write": ["write", "create", "save", "edit", "modify", "update", "delete"],
            "code": ["code", "programming", "script", "function", "debug", "refactor", "python", "javascript"],
            "web_search": ["search", "find information", "look up", "what is", "who is", "when did", "latest"],
            "system": ["open", "close", "start", "stop", "restart", "shutdown", "launch"],
            "reminder": ["remind me", "schedule", "set alarm", "notify", "remember to", "todo"],
        }

        scores = {}
        for intent, keywords in patterns.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                scores[intent] = score

        if scores:
            best_intent = max(scores, key=scores.get)
            confidence = min(0.5 + (scores[best_intent] * 0.15), 0.95)
        else:
            best_intent = "question" if any(w in text_lower for w in ["what", "why", "how", "?"]) else "general"
            confidence = 0.5

        # Determine actions
        actions = self._get_actions_for_intent(best_intent)

        return {
            "intent": best_intent,
            "confidence": confidence,
            "entities": self._extract_entities(text),
            "suggested_actions": actions,
            "requires_reasoning": best_intent in ["code", "analysis"],
            "requires_action": len(actions) > 0,
        }

    def _get_actions_for_intent(self, intent: str) -> List[str]:
        """Map intents to actions."""
        action_map = {
            "file_read": ["read_file", "list_directory", "search_files"],
            "file_write": ["write_file", "create_directory"],
            "code": ["run_code", "analyze_code", "debug_code"],
            "web_search": ["search_web", "fetch_page"],
            "system": ["open_app", "close_app", "screenshot"],
            "reminder": ["create_reminder", "list_reminders"],
        }
        return action_map.get(intent, [])

    def _extract_entities(self, text: str) -> Dict[str, Any]:
        """Extract entities from text using simple patterns."""
        import re

        entities = {}

        # File paths
        file_paths = re.findall(r'[A-Za-z]:\\[^\s]+|\/[^\s]+\.[a-zA-Z]+', text)
        if file_paths:
            entities["file_paths"] = file_paths

        # URLs
        urls = re.findall(r'https?://[^\s]+', text)
        if urls:
            entities["urls"] = urls

        # Email addresses
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        if emails:
            entities["emails"] = emails

        # Numbers
        numbers = re.findall(r'\b\d+\.?\d*\b', text)
        if numbers:
            entities["numbers"] = [float(n) for n in numbers]

        return entities

    async def train(self, examples: List[Dict[str, Any]]) -> None:
        """Fine-tune on user examples."""
        logger.info("Training intent classifier", examples=len(examples))
        # Would fine-tune model here
