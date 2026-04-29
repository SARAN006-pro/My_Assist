"""
jarvis/__init__.py — Platform factory.

build_jarvis() wires every component and returns a ready JarvisAgent.
All caller code (main.py) uses this one function — never instantiates components directly.
"""

from __future__ import annotations
from core.registry import ToolRegistry
from core.agent import JarvisAgent
from memory.session import SessionMemory
from memory.longterm import LongTermMemory
from interface.display import Display
from config import cfg

# Tool modules
from tools import web_tools, computer_tools, file_tools, code_tools


def build_jarvis(max_iterations: int | None = None) -> tuple[JarvisAgent, Display]:
    """
    Wire all components and return (JarvisAgent, Display).
    
    Returns Display separately so main.py can use it for startup/shutdown messages.
    """
    # ── Registry & tools ──────────────────────────────────────────────────
    registry = ToolRegistry()
    web_tools.register(registry)
    computer_tools.register(registry)
    file_tools.register(registry)
    code_tools.register(registry)

    # ── Memory ────────────────────────────────────────────────────────────
    session  = SessionMemory()
    longterm = LongTermMemory()

    # ── Display ───────────────────────────────────────────────────────────
    display = Display()

    # ── Agent ─────────────────────────────────────────────────────────────
    agent = JarvisAgent(
        registry=registry,
        session=session,
        longterm=longterm,
        display=display,
        max_iterations=max_iterations or cfg.MAX_ITERATIONS,
    )

    return agent, display
