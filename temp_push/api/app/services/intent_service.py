"""
Intent Service - Intent classification and entity extraction
"""

from typing import Dict, Any, List
import structlog

logger = structlog.get_logger(__name__)


# Intent patterns for rule-based classification
INTENT_PATTERNS = {
    "greeting": {
        "patterns": ["hello", "hi", "hey", "good morning", "good evening", "howdy"],
        "actions": [],
    },
    "file_read": {
        "patterns": ["read", "open", "show", "display", "view", "find", "search for"],
        "actions": ["read_file", "search_files"],
    },
    "file_write": {
        "patterns": ["write", "create", "save", "edit", "modify", "update"],
        "actions": ["write_file"],
    },
    "code": {
        "patterns": ["code", "programming", "script", "function", "debug", "refactor"],
        "actions": ["run_code", "analyze_code"],
    },
    "web_search": {
        "patterns": ["search", "find information", "look up", "what is", "who is", "when did"],
        "actions": ["search_web", "fetch_page"],
    },
    "system": {
        "patterns": ["open", "close", "start", "stop", "restart", "shutdown"],
        "actions": ["open_app", "close_app"],
    },
    "reminder": {
        "patterns": ["remind me", "schedule", "set alarm", "notify", "remember to"],
        "actions": ["create_reminder"],
    },
    "question": {
        "patterns": ["what", "why", "how", "when", "where", "who", "can you"],
        "actions": [],
    },
}


class IntentService:
    """
    Intent classification service.
    Uses rule-based patterns with extensibility for ML models.
    """

    def __init__(self):
        self.patterns = INTENT_PATTERNS

    async def classify(self, text: str) -> Dict[str, Any]:
        """
        Classify user intent from text.
        Returns intent type, confidence, entities, and suggested actions.
        """
        text_lower = text.lower()

        # Match patterns
        matched_intents = []
        for intent_name, intent_data in self.patterns.items():
            for pattern in intent_data["patterns"]:
                if pattern in text_lower:
                    matched_intents.append({
                        "intent": intent_name,
                        "pattern": pattern,
                        "actions": intent_data["actions"],
                    })
                    break

        # Determine best match
        if matched_intents:
            # Prefer longer pattern matches
            best = max(matched_intents, key=lambda x: len(x["pattern"]))
            confidence = 0.85
            intent_type = best["intent"]
            actions = best["actions"]
        else:
            # Default to question/general
            intent_type = "question"
            confidence = 0.5
            actions = []

        # Extract entities
        entities = self._extract_entities(text)

        return {
            "intent": intent_type,
            "confidence": confidence,
            "entities": entities,
            "suggested_actions": actions,
            "requires_reasoning": intent_type in ["code", "analysis"],
            "requires_action": len(actions) > 0,
        }

    def _extract_entities(self, text: str) -> Dict[str, Any]:
        """Extract entities from text."""
        entities = {}

        # Extract file paths
        import re
        file_paths = re.findall(r'[A-Za-z]:\\[^\s]+|\/[^\s]+\.[a-zA-Z]+', text)
        if file_paths:
            entities["file_paths"] = file_paths

        # Extract URLs
        urls = re.findall(r'https?://[^\s]+', text)
        if urls:
            entities["urls"] = urls

        # Extract numbers
        numbers = re.findall(r'\d+', text)
        if numbers:
            entities["numbers"] = [int(n) for n in numbers]

        # Extract quoted strings
        quoted = re.findall(r'"([^"]+)"', text)
        if quoted:
            entities["quoted_strings"] = quoted

        return entities
