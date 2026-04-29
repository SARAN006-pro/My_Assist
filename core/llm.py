"""
core/llm.py — Groq API integration.

Uses Groq's OpenAI-compatible API for fast inference.
Groq is the primary provider — fast (up to 1000+ TPS), generous free tier.
"""

from __future__ import annotations
import json
import time
import requests
from requests.exceptions import RequestException, ConnectionError, Timeout
from config import cfg
import logging

_logger = logging.getLogger("jarvis.llm")

# Configure logging for this module
_handler = logging.StreamHandler()
_handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s"))
_logger.addHandler(_handler)
_logger.setLevel(logging.DEBUG)


# ── System prompts ─────────────────────────────────────────────────────────
# Full personality prompt (used when no tools — preserves JARVIS character)
_FULL_SYSTEM = (
    "You are JARVIS — Just A Rather Very Intelligent System. "
    "You are a personal AI assistant running on the user's Windows PC. "
    "You have access to real tools: web search, file management, code execution, "
    "computer control, and more. Be sharp, efficient, witty. Address user as 'sir'. "
    "Windows paths use backslashes. Be concise — user hears you speak."
)
# Short prompt (under 200 tokens — fits within 8b free tier TPM even with tools)
_SHORT_SYSTEM = "You are JARVIS, a Windows PC assistant. Use tools to help. Be concise."


# ── Groq response wrapper ─────────────────────────────────────────────────────

class _GroqResponse:
    """
    Normalized response from Groq.

    stop_reason is mapped to match Anthropic's vocabulary
    so the agent loop works unchanged:
      - "stop"             → "end_turn"
      - "tool_calls"       → "tool_use"
      - "length"           → "max_tokens"
    """

    def __init__(self, data: dict) -> None:
        self._data = data
        choice = data["choices"][0]
        raw_reason = choice.get("finish_reason", "unknown")

        # Normalize to Anthropic vocabulary
        if raw_reason == "stop":
            self.stop_reason = "end_turn"
        elif raw_reason == "tool_calls":
            self.stop_reason = "tool_use"
        elif raw_reason in ("length", "content_filter"):
            self.stop_reason = "max_tokens"
        else:
            self.stop_reason = raw_reason

        # Extract content (may be None when response is purely tool calls)
        msg = choice.get("message", {})
        self.content = msg.get("content") or ""

        # Extract tool_calls if any
        self.tool_calls = []
        raw_calls = msg.get("tool_calls", []) or []
        for call in raw_calls:
            args_str = call["function"]["arguments"]
            try:
                args = json.loads(args_str) if args_str else {}
            except json.JSONDecodeError:
                args = {"raw": args_str}
            self.tool_calls.append({
                "id":    call["id"],
                "name":  call["function"]["name"],
                "input": args,
            })

    @property
    def usage(self) -> dict:
        return self._data.get("usage", {})


class _FallbackResponse:
    """Fallback when Groq API is unavailable."""
    def __init__(self, content: str) -> None:
        self.content = content
        self.stop_reason = "end_turn"
        self.tool_calls: list[dict] = []

    @property
    def usage(self) -> dict:
        return {}


# ── Tool schema transformer ───────────────────────────────────────────────────

def _transform_tools_for_groq(tools: list[dict]) -> list[dict]:
    """
    Transform Anthropic-style flat tool schemas to Groq's nested function format.

    Anthropic style (flat):
        {"type": "function", "name": "search_web", "parameters": {...}}

    Groq style (nested):
        {"type": "function", "function": {"name": "search_web", "parameters": {...}}}

    Also normalises schemas that are missing the type field.
    """
    transformed = []
    for tool in tools:
        # Already in Groq format (has "function" key)
        if "function" in tool:
            # Ensure type="function" is present
            if tool.get("type") != "function":
                transformed.append({**tool, "type": "function"})
            else:
                transformed.append(tool)
        # Anthropic flat format (no "function" key)
        else:
            name = tool.get("name", "")
            params = tool.get("parameters", {})
            desc = tool.get("description", "")
            if not name:
                _logger.warning("Tool schema missing 'name' field, skipping: %s", tool)
                continue
            transformed.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": desc,
                    "parameters": params,
                },
            })
    return transformed


def _validate_payload(body: dict) -> list[str]:
    """
    Validate the request payload before sending to Groq.
    Returns list of error strings (empty = valid).
    """
    errors = []

    messages = body.get("messages", [])
    if not messages:
        errors.append("messages is empty")
        return errors

    # Check role ordering: system first, then alternating user/assistant
    for i, msg in enumerate(messages):
        role = msg.get("role", "")
        content = msg.get("content", "")
        tool_calls = msg.get("tool_calls", [])

        if role not in ("system", "user", "assistant", "tool"):
            errors.append(f"message[{i}]: invalid role '{role}'")

        if role == "tool":
            tool_call_id = msg.get("tool_call_id", "")
            if not tool_call_id:
                errors.append(f"message[{i}]: tool role missing tool_call_id")

        if content is None:
            errors.append(f"message[{i}]: content is None (should be string or absent)")
        elif not isinstance(content, str):
            errors.append(f"message[{i}]: content must be str, got {type(content).__name__}")

        if tool_calls:
            if not isinstance(tool_calls, list):
                errors.append(f"message[{i}]: tool_calls must be list")
            else:
                for tc in tool_calls:
                    if not isinstance(tc, dict):
                        errors.append(f"message[{i}]: tool_call must be dict")
                        continue
                    tc_id = tc.get("id", "")
                    tc_fn = tc.get("function", {})
                    tc_type = tc.get("type", "")
                    if not tc_id:
                        errors.append(f"message[{i}]: tool_call missing id")
                    if tc_type != "function":
                        errors.append(f"message[{i}]: tool_call missing type='function'")
                    if not isinstance(tc_fn, dict):
                        errors.append(f"message[{i}]: tool_call.function must be dict")
                        continue
                    fn_name = tc_fn.get("name", "")
                    fn_args = tc_fn.get("arguments", "")
                    if not fn_name:
                        errors.append(f"message[{i}]: tool_call.function.name is empty")
                    if not isinstance(fn_args, str):
                        errors.append(f"message[{i}]: tool_call.function.arguments must be str")

    # Validate tools parameter
    tools = body.get("tools")
    if tools is not None:
        if not isinstance(tools, list):
            errors.append("tools must be a list")
        else:
            for i, tool in enumerate(tools):
                if not isinstance(tool, dict):
                    errors.append(f"tools[{i}]: must be dict")
                    continue
                if tool.get("type") != "function":
                    errors.append(f"tools[{i}]: missing type='function'")
                fn = tool.get("function", {})
                if not isinstance(fn, dict):
                    errors.append(f"tools[{i}]: missing 'function' dict")
                elif not fn.get("name"):
                    errors.append(f"tools[{i}]: function.name is empty")

    return errors


# ── Tool result builder (OpenAI format) ──────────────────────────────────────

def _build_tool_result(tool_results: list[dict]) -> dict:
    return [
        {
            "role": "tool",
            "tool_call_id": r["tool_use_id"],
            "content": str(r["content"]),
        }
        for r in tool_results
    ]


# ── Groq client ────────────────────────────────────────────────────────────────

class _GroqClient:
    BASE_URL = "https://api.groq.com/openai/v1"
    MAX_RETRIES = 3
    RETRY_DELAY = 2.0  # seconds

    def __init__(self) -> None:
        self.api_key = cfg.GROQ_API_KEY
        self.model = cfg.GROQ_MODEL

    def _make_request(self, body: dict, headers: dict) -> requests.Response:
        """Make request with retries and proper error handling."""
        for attempt in range(self.MAX_RETRIES):
            try:
                response = requests.post(
                    f"{self.BASE_URL}/chat/completions",
                    headers=headers,
                    json=body,
                    timeout=30,
                )

                if response.status_code == 429:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
                    continue

                if response.status_code in {500, 502, 503, 504}:
                    time.sleep(self.RETRY_DELAY)
                    continue

                return response

            except (ConnectionError, Timeout):
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)
                    continue
                raise
            except RequestException:
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)
                    continue
                raise

        raise RequestException("All retries exhausted")

    def complete(
        self,
        messages: list[dict],
        system: str = "",
        tools: list[dict] | None = None,
        max_tokens: int | None = None,
    ) -> _GroqResponse | _FallbackResponse:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        body: dict = {
            "model": self.model,
            "max_tokens": max_tokens or cfg.MAX_TOKENS,
        }

        # Groq does not support the 'system' top-level param.
        # Inject as a role=system message at the front instead.
        if system:
            body["messages"] = [{"role": "system", "content": system}] + list(messages)
        else:
            body["messages"] = list(messages)

        if tools:
            body["tools"] = _transform_tools_for_groq(tools)

        # ── Validate payload before sending ───────────────────────────────
        validation_errors = _validate_payload(body)
        if validation_errors:
            _logger.error("Payload validation errors: %s", validation_errors)
            return _FallbackResponse(
                f"Internal error: malformed request payload: {validation_errors[0]}"
            )

        # ── Log the outgoing request ──────────────────────────────────────
        _logger.info("=== LLM REQUEST ============================================")
        _logger.info("system (first 300 chars): %s", system[:300] if system else "(none)")
        _logger.info("messages count: %d", len(messages))
        for i, msg in enumerate(messages):
            role = msg.get("role", "?")
            content = msg.get("content", "")
            tc = msg.get("tool_calls", [])
            # Truncate content for readability
            content_preview = content[:200] + "..." if len(str(content)) > 200 else content
            _logger.info("  [%d] role=%s content=%s tool_calls=%s",
                         i, role, repr(content_preview)[:100], len(tc))
        if tools:
            _logger.info("tools count: %d names=%s",
                         len(tools), [t.get("function", t).get("name", "?") for t in tools])
        _logger.info("body max_tokens=%s tools=%s",
                     body.get("max_tokens"), "yes" if "tools" in body else "no")

        try:
            response = self._make_request(body, headers)
        except RequestException:
            _logger.error("Connection error reaching Groq API")
            return _FallbackResponse(
                "I'm having trouble reaching the AI model right now, sir. "
                "Please check your internet connection and try again in a moment."
            )

        # ── Log the raw response ──────────────────────────────────────────
        _logger.info("=== LLM RESPONSE ===========================================")
        _logger.info("status_code=%d", response.status_code)
        _logger.info("body (first 500 chars): %s", response.text[:500])

        # ── Handle known error codes ──────────────────────────────────────
        if response.status_code == 400:
            err_data = response.json()
            err_msg = err_data.get("error", {}).get("message", "")
            err_type = err_data.get("error", {}).get("type", "")
            err_code = err_data.get("error", {}).get("code", "")
            _logger.warning("HTTP 400 error: %s | type=%s | code=%s", err_msg, err_type, err_code)

            # Use the actual body["messages"] which has system prepended
            current_msgs = body["messages"]

            if "system" in err_msg.lower() and "unsupported" in err_msg.lower():
                _logger.info("Retrying without separate system message...")
                msgs = list(current_msgs)
                if msgs and msgs[0].get("role") == "user":
                    system_prefix = f"[System note: {system[:500]}]\n\n" if system else ""
                    msgs[0] = {"role": "user",
                               "content": system_prefix + msgs[0]["content"]}
                else:
                    msgs = [{"role": "system", "content": system[:500]}] + msgs
                body2 = dict(body, messages=msgs)
                body2.pop("tools", None)
                body2.pop("tool_choice", None)
                _logger.info("Retry payload messages count: %d", len(msgs))
                try:
                    response2 = self._make_request(body2, headers)
                    _logger.info("Retry status: %d body: %s", response2.status_code, response2.text[:300])
                    if response2.status_code == 200:
                        return _GroqResponse(response2.json())
                    # If retry also fails, fall through to error response
                    err_data = response2.json()
                    err_msg = err_data.get("error", {}).get("message", err_msg)
                except RequestException:
                    pass
            elif "failed_generation" in err_msg or "tool_use_failed" in err_msg:
                _logger.info("Retrying without tools (model tried non-existent tool)...")
                body2 = dict(body)
                body2.pop("tools", None)
                body2.pop("tool_choice", None)
                try:
                    response2 = self._make_request(body2, headers)
                    _logger.info("Retry status: %d", response2.status_code)
                    if response2.status_code == 200:
                        return _GroqResponse(response2.json())
                    err_data = response2.json()
                    err_msg = err_data.get("error", {}).get("message", err_msg)
                except RequestException:
                    pass

            # All retries failed — return a useful error with the actual API message
            return _FallbackResponse(
                f"AI model error (HTTP 400): {err_msg}\n"
                f"Error type: {err_type} | code: {err_code}\n"
                f"This may be caused by a malformed request or unsupported parameter."
            )

        if response.status_code == 413:
            _logger.warning("HTTP 413 — request too large for model context")
            if system and system != _SHORT_SYSTEM:
                body2 = dict(body)
                body2["messages"] = [{"role": "system", "content": _SHORT_SYSTEM}] + list(messages)
                body2.pop("tools", None)
                body2.pop("tool_choice", None)
                try:
                    response2 = self._make_request(body2, headers)
                    if response2.status_code == 200:
                        return _GroqResponse(response2.json())
                except RequestException:
                    pass
            return _FallbackResponse(
                "The request was too large for the free tier. "
                "Consider switching to the 70B model or upgrading your Groq plan."
            )

        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            _logger.error("HTTP error: %s", exc)
            return _FallbackResponse(
                f"AI model error (HTTP {response.status_code}). "
                f"Details: {response.text[:200]}"
            )

        return _GroqResponse(response.json())


# ── Lazy client singleton ───────────────────────────────────────────────────────

_client: _GroqClient | None = None


def _get_client() -> _GroqClient:
    global _client
    if _client is None:
        _client = _GroqClient()
    return _client


# ── Public API ─────────────────────────────────────────────────────────────────

def complete(
    messages: list[dict],
    system: str = "",
    tools: list[dict] | None = None,
    max_tokens: int | None = None,
) -> _GroqResponse | _FallbackResponse:
    """Core API call. Returns _GroqResponse or _FallbackResponse."""
    return _get_client().complete(
        messages=messages,
        system=system,
        tools=tools,
        max_tokens=max_tokens,
    )


def extract_text(response: _GroqResponse | _FallbackResponse) -> str:
    return response.content


def extract_tool_calls(response: _GroqResponse | _FallbackResponse) -> list[dict]:
    return response.tool_calls


def build_tool_result_message(tool_results: list[dict]) -> dict:
    return _build_tool_result(tool_results)