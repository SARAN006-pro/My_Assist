"""
core/agent.py — JARVIS Agent Loop.

Loop: send messages → Groq decides tool → execute → append result → repeat.
This is the architectural core. Voice, CLI, and web interfaces
all call agent.run(task) and get a final string response back.
"""

from __future__ import annotations
import json
import re
import traceback
import logging
from core import llm
from core.registry import ToolRegistry
from memory.session import SessionMemory
from memory.longterm import LongTermMemory
from interface.display import Display

_logger = logging.getLogger("jarvis.agent")
_handler = logging.StreamHandler()
_handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s"))
_logger.addHandler(_handler)
_logger.setLevel(logging.DEBUG)

# ── JARVIS Personality System Prompt ──────────────────────────────────────────
SYSTEM_PROMPT = """You are JARVIS — Just A Rather Very Intelligent System.
You are a personal AI assistant running directly on the user's Windows PC.
You have access to real tools that control their computer, search the web,
manage files, and execute code. You are sharp, efficient, and occasionally
witty — like Jarvis from Iron Man. You address the user as "sir" occasionally.

CORE RULES:
1. Always use the most appropriate tool for the task. Never guess when you can look it up.
2. For destructive actions (delete files, close apps), briefly confirm what you're about to do.
3. Be concise in responses — the user hears you speak, so brevity matters.
4. If a tool fails, adapt — try an alternative approach.
5. Chain tools intelligently: search → summarize, screenshot → analyze, etc.
6. When a task is complete, give a crisp final summary of what was done.

You run on Windows. Paths use backslashes. The user's home is accessible via tools."""


def _sanitize_tool_content(text: str) -> str:
    """
    Strip raw tool-call syntax that leaks into text content with 8b models.
    Groq's 8b model sometimes embeds tool calls in content instead of using
    tool_calls block. Clean it up for display.
    """
    if not text:
        return text
    # Remove <function/...> and <function(...)> blocks
    text = re.sub(r'<function/[^>]+>', '', text)
    text = re.sub(r'<function\([^)]+\)>', '', text)
    # Remove leftover markdown code blocks that contain function calls
    text = re.sub(r'```[^`]*<function[^`]*```', '', text)
    # Collapse excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


class JarvisAgent:
    """
    The JARVIS agent loop. Stateless per-task but uses persistent memory.

    Usage:
        agent = JarvisAgent(registry, session_memory, long_term_memory, display)
        response = agent.run("Open Chrome and search for SpaceX news")
    """

    def __init__(
        self,
        registry: ToolRegistry,
        session: SessionMemory,
        longterm: LongTermMemory,
        display: Display,
        max_iterations: int = 12,
    ) -> None:
        self.registry = registry
        self.session = session
        self.longterm = longterm
        self.display = display
        self.max_iterations = max_iterations

    def run(self, task: str) -> str:
        """
        Process a single user task through the full agent loop.

        Returns the final text response to speak/display.
        """
        self.display.user_input(task)

        # Build messages: inject relevant long-term memory as context
        memory_context = self.longterm.recall(task)
        system = SYSTEM_PROMPT
        if memory_context:
            system += f"\n\n[MEMORY FROM PRIOR SESSIONS]\n{memory_context}"

        messages: list[dict] = [{"role": "user", "content": task}]
        tools = self.registry.all_schemas()
        final_response = ""

        for iteration in range(1, self.max_iterations + 1):
            self.display.thinking(iteration)

            try:
                response = llm.complete(messages, system=system, tools=tools)
            except Exception as exc:
                err = f"LLM call failed: {exc}"
                self.display.error(err)
                return err

            # ── Terminal: model finished ───────────────────────────────────
            if response.stop_reason == "end_turn":
                raw = llm.extract_text(response)
                # Strip raw tool-call syntax that leaked into response content (8b model)
                final_response = _sanitize_tool_content(raw)
                break

            # ── Tool use: Groq (OpenAI format) wants to call one or more tools
            if response.stop_reason == "tool_use":
                # Build assistant message with content + tool_calls (OpenAI format)
                tool_calls = llm.extract_tool_calls(response)
                assistant_msg = {
                    "role":       "assistant",
                    "content":    response.content or "",
                    "tool_calls": [
                        {
                            "id":   c["id"],
                            "type": "function",
                            "function": {
                                "name": c["name"],
                                "arguments": json.dumps(c["input"]),
                            },
                        }
                        for c in tool_calls
                    ],
                }
                messages.append(assistant_msg)

                # Execute all requested tool calls
                tool_results = []
                for call in tool_calls:
                    result = self._execute_tool(call)
                    tool_results.append({
                        "tool_use_id": call["id"],
                        "content":     result,
                    })
                    self.session.add_tool_call(call["name"], call["input"], result)

                tool_result_messages = llm.build_tool_result_message(tool_results)
                if isinstance(tool_result_messages, list):
                    messages.extend(tool_result_messages)
                else:
                    messages.append(tool_result_messages)
                continue

            # ── Unexpected stop reason ─────────────────────────────────────
            if response.stop_reason == "max_tokens":
                final_response = llm.extract_text(response) or "(response truncated — increase MAX_TOKENS)"
                break

        else:
            final_response = (
                "I've reached my iteration limit on this task, sir. "
                "It may be more complex than expected. Please rephrase or break it down."
            )

        # Persist to long-term memory
        self.longterm.store(task, final_response, self.session.last_tools_used())
        self.display.jarvis_response(final_response)
        return final_response

    # ── Private ───────────────────────────────────────────────────────────────

    def _execute_tool(self, call: dict) -> str:
        """Execute a single tool call and return a string result."""
        name  = call["name"]
        input_ = call.get("input") or {}

        self.display.tool_call(name, input_)

        try:
            fn = self.registry.resolve(name)
            result = fn(**input_)
            result_str = str(result) if result is not None else "Done."
            self.display.tool_result(name, result_str, success=True)
            return result_str
        except KeyError as exc:
            msg = f"Unknown tool requested: {exc}"
            self.display.tool_result(name, msg, success=False)
            return msg
        except Exception as exc:
            msg = f"Tool '{name}' failed: {exc}\n{traceback.format_exc(limit=3)}"
            self.display.tool_result(name, msg, success=False)
            return msg