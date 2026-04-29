"""
Context Manager - Manages conversation history, user preferences,
and cross-session memory with persistence.
"""

from __future__ import annotations
import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class ConversationTurn:
    """Single turn in a conversation."""
    user_input: str
    assistant_output: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    intent: Optional[Dict[str, Any]] = None
    confidence: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class UserPreferences:
    """User preferences and settings."""
    language: str = "en-US"
    personality: str = "professional"  # professional, casual, humorous
    voice_enabled: bool = True
    notification_preferences: Dict[str, bool] = field(default_factory=lambda: {
        "email": True,
        "reminders": True,
        "social": False,
    })
    theme: str = "dark"
    timezone: str = "UTC"
    name: Optional[str] = None
    learning_enabled: bool = True
    privacy_mode: bool = False


class ConversationContext:
    """In-memory conversation context."""

    def __init__(self, user_id: str, preferences: Optional[UserPreferences] = None):
        self.user_id = user_id
        self.preferences = preferences or UserPreferences()
        self.turns: List[ConversationTurn] = []
        self.session_id: str = ""
        self.started_at: datetime = datetime.now()
        self.current_task: Optional[str] = None
        self.entities: Dict[str, Any] = {}  # Extracted entities
        self.flags: Dict[str, bool] = {}  # Context flags

    def add_turn(
        self,
        user_input: str,
        assistant_output: Optional[str] = None,
        intent: Optional[Dict[str, Any]] = None,
        confidence: float = 0.0,
    ) -> None:
        """Add a conversation turn."""
        turn = ConversationTurn(
            user_input=user_input,
            assistant_output=assistant_output,
            intent=intent,
            confidence=confidence,
        )
        self.turns.append(turn)

    def recent_turns(self, count: int = 10) -> List[ConversationTurn]:
        """Get recent conversation turns."""
        return self.turns[-count:]

    def get_full_history(self) -> List[Dict[str, Any]]:
        """Get full conversation history as dict."""
        return [
            {
                "user": turn.user_input,
                "assistant": turn.assistant_output,
                "timestamp": turn.timestamp.isoformat(),
                "intent": turn.intent,
            }
            for turn in self.turns
        ]

    def add_entity(self, key: str, value: Any) -> None:
        """Add extracted entity to context."""
        self.entities[key] = value

    def get_entity(self, key: str) -> Optional[Any]:
        """Get entity from context."""
        return self.entities.get(key)

    def set_flag(self, key: str, value: bool = True) -> None:
        """Set a context flag."""
        self.flags[key] = value

    def get_flag(self, key: str) -> bool:
        """Get a context flag."""
        return self.flags.get(key, False)

    def clear(self) -> None:
        """Clear conversation history but keep preferences."""
        self.turns.clear()
        self.entities.clear()
        self.flags.clear()


class ContextManager:
    """
    Manages conversation contexts with persistence and cross-session memory.
    """

    def __init__(self, config: "Config"):
        self.config = config
        self.contexts: Dict[str, ConversationContext] = {}
        self.active_context: Optional[ConversationContext] = None
        self.memory_path = Path(config.rag.knowledge_base_path) / "contexts"
        self.memory_path.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()

    async def initialize(self) -> None:
        """Initialize context manager."""
        logger.info("Initializing Context Manager")
        # Load any persisted contexts
        await self._load_contexts()

    async def _load_contexts(self) -> None:
        """Load persisted contexts from disk."""
        try:
            for file in self.memory_path.glob("*.json"):
                async with self._lock:
                    with open(file) as f:
                        data = json.load(f)
                        ctx = self._deserialize_context(data)
                        self.contexts[ctx.user_id] = ctx
        except Exception as e:
            logger.warning("Failed to load contexts", error=str(e))

    def _serialize_context(self, ctx: ConversationContext) -> Dict[str, Any]:
        """Serialize context to dict."""
        return {
            "user_id": ctx.user_id,
            "preferences": {
                "language": ctx.preferences.language,
                "personality": ctx.preferences.personality,
                "voice_enabled": ctx.preferences.voice_enabled,
                "notification_preferences": ctx.preferences.notification_preferences,
                "theme": ctx.preferences.theme,
                "timezone": ctx.preferences.timezone,
                "name": ctx.preferences.name,
                "learning_enabled": ctx.preferences.learning_enabled,
                "privacy_mode": ctx.preferences.privacy_mode,
            },
            "turns": [
                {
                    "user_input": t.user_input,
                    "assistant_output": t.assistant_output,
                    "timestamp": t.timestamp.isoformat(),
                    "intent": t.intent,
                    "confidence": t.confidence,
                }
                for t in ctx.turns
            ],
            "session_id": ctx.session_id,
            "started_at": ctx.started_at.isoformat(),
            "entities": ctx.entities,
            "flags": ctx.flags,
        }

    def _deserialize_context(self, data: Dict[str, Any]) -> ConversationContext:
        """Deserialize context from dict."""
        prefs = UserPreferences(**data["preferences"])
        ctx = ConversationContext(
            user_id=data["user_id"],
            preferences=prefs,
        )
        ctx.session_id = data.get("session_id", "")
        ctx.started_at = datetime.fromisoformat(data["started_at"])
        ctx.entities = data.get("entities", {})
        ctx.flags = data.get("flags", {})

        for turn_data in data.get("turns", []):
            turn = ConversationTurn(
                user_input=turn_data["user_input"],
                assistant_output=turn_data.get("assistant_output"),
                timestamp=datetime.fromisoformat(turn_data["timestamp"]),
                intent=turn_data.get("intent"),
                confidence=turn_data.get("confidence", 0.0),
            )
            ctx.turns.append(turn)

        return ctx

    async def get_context(
        self,
        user_id: str = "default",
        create: bool = True,
    ) -> ConversationContext:
        """Get or create a conversation context."""
        async with self._lock:
            if user_id in self.contexts:
                return self.contexts[user_id]

            if create:
                ctx = ConversationContext(user_id=user_id)
                self.contexts[user_id] = ctx
                self.active_context = ctx
                return ctx

        raise ValueError(f"Context for user {user_id} not found")

    async def set_active_context(self, user_id: str) -> None:
        """Set the active conversation context."""
        ctx = await self.get_context(user_id)
        self.active_context = ctx

    async def update_preferences(
        self,
        user_id: str,
        preferences: Dict[str, Any],
    ) -> None:
        """Update user preferences."""
        ctx = await self.get_context(user_id)
        for key, value in preferences.items():
            if hasattr(ctx.preferences, key):
                setattr(ctx.preferences, key, value)
        await self._persist_context(ctx)

    async def save_turn(
        self,
        user_id: str,
        user_input: str,
        assistant_output: Optional[str] = None,
        intent: Optional[Dict[str, Any]] = None,
        confidence: float = 0.0,
    ) -> None:
        """Save a conversation turn."""
        ctx = await self.get_context(user_id)
        ctx.add_turn(user_input, assistant_output, intent, confidence)
        await self._persist_context(ctx)

    async def _persist_context(self, ctx: ConversationContext) -> None:
        """Persist context to disk."""
        async with self._lock:
            file_path = self.memory_path / f"{ctx.user_id}.json"
            with open(file_path, "w") as f:
                json.dump(self._serialize_context(ctx), f, indent=2)

    async def save(self) -> None:
        """Save all contexts."""
        for ctx in self.contexts.values():
            await self._persist_context(ctx)
        logger.info("Contexts saved", count=len(self.contexts))

    async def get_session_summary(self, user_id: str = "default") -> Dict[str, Any]:
        """Get a summary of the conversation session."""
        ctx = await self.get_context(user_id)
        return {
            "user_id": ctx.user_id,
            "session_id": ctx.session_id,
            "started_at": ctx.started_at.isoformat(),
            "turn_count": len(ctx.turns),
            "duration_minutes": (datetime.now() - ctx.started_at).total_seconds() / 60,
            "entities": ctx.entities,
            "flags": ctx.flags,
        }
