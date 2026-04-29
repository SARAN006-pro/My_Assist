"""
core/registry.py — Tool Registry.

Maps tool names to (callable, schema) pairs.
The agent loop never imports tools directly — it resolves by name.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Callable


@dataclass
class ToolEntry:
    fn: Callable
    schema: dict  # Anthropic tool schema {name, description, input_schema}


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolEntry] = {}

    def register(self, schema: dict, fn: Callable) -> None:
        """Register a tool with its Anthropic schema and callable."""
        # Support both flat Anthropic format and nested Groq format
        name = schema.get("function", {}).get("name") or schema.get("name")
        if not name:
            raise ValueError(f"Tool schema missing 'name' field: {schema}")
        if name in self._tools:
            raise ValueError(f"Tool '{name}' already registered.")
        self._tools[name] = ToolEntry(fn=fn, schema=schema)

    def resolve(self, name: str) -> Callable:
        if name not in self._tools:
            available = ", ".join(self._tools)
            raise KeyError(f"Unknown tool '{name}'. Available: {available}")
        return self._tools[name].fn

    def all_schemas(self) -> list[dict]:
        """Return all tool schemas for the Claude API tools parameter."""
        return [entry.schema for entry in self._tools.values()]

    def names(self) -> list[str]:
        return list(self._tools.keys())

    def __contains__(self, name: str) -> bool:
        return name in self._tools
