"""
memory/session.py — Session (short-term) memory.

Tracks tool calls and results within a single JARVIS session.
Cleared when JARVIS restarts. Provides context for multi-turn conversations.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ToolCall:
    name: str
    input: dict
    result: str
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))


class SessionMemory:
    """Ordered log of tool calls in the current session."""

    def __init__(self) -> None:
        self._calls: list[ToolCall] = []
        self._conversation: list[dict] = []  # raw user/assistant turns

    def add_tool_call(self, name: str, input_: dict, result: str) -> None:
        self._calls.append(ToolCall(name=name, input=input_, result=result))

    def add_turn(self, role: str, content: str) -> None:
        """Record a conversation turn (user or assistant)."""
        self._conversation.append({
            "role":      role,
            "content":   content,
            "timestamp": datetime.now().isoformat(),
        })

    def last_tools_used(self, n: int = 5) -> list[str]:
        """Return the names of the last N tools called."""
        return [c.name for c in self._calls[-n:]]

    def summary(self) -> str:
        """Formatted summary of this session's activity."""
        if not self._calls:
            return "(no tool calls this session)"
        lines = []
        for c in self._calls:
            result_preview = c.result[:120] + "…" if len(c.result) > 120 else c.result
            lines.append(f"[{c.timestamp}] {c.name}({c.input}) → {result_preview}")
        return "\n".join(lines)

    def clear(self) -> None:
        self._calls.clear()
        self._conversation.clear()

    def __len__(self) -> int:
        return len(self._calls)
