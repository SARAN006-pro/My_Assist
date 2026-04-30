"""
Groq Service - LLM API with tool calling (web search) and full context window
"""

from typing import List, Dict, Any, Optional, AsyncIterator
import httpx
import structlog
import time
import json

from app.core.config import settings

logger = structlog.get_logger(__name__)

# Web search tool definition for Groq tool calling
WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": (
            "Search the web for current information, news, facts, prices, weather, "
            "documentation, or anything that may have changed recently. "
            "Use this whenever the user asks about something that requires up-to-date data."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to look up",
                },
                "num_results": {
                    "type": "integer",
                    "description": "Number of results to return (1-5)",
                    "default": 3,
                },
            },
            "required": ["query"],
        },
    },
}

# Model context window limits (tokens)
MODEL_CONTEXT_WINDOWS = {
    "llama-3.1-8b-instant": 128_000,
    "llama-3.3-70b-versatile": 128_000,
    "llama-3.1-70b-versatile": 128_000,
    "qwen/qwen3-32b": 128_000,
    "mixtral-8x7b-32768": 32_768,
    "gemma2-9b-it": 8_192,
}

# Max output tokens per model (Groq limits)
MODEL_MAX_OUTPUT = {
    "llama-3.1-8b-instant": 8_192,
    "llama-3.3-70b-versatile": 8_192,   # Groq caps at 8192 even though context is 128k
    "llama-3.1-70b-versatile": 8_192,
    "qwen/qwen3-32b": 8_192,
    "mixtral-8x7b-32768": 8_192,
    "gemma2-9b-it": 8_192,
}


class GroqService:
    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.client: Optional[httpx.AsyncClient] = None

    async def initialize(self):
        if not self.client:
            self.client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=180.0,  # longer timeout for large responses
            )

    async def close(self):
        if self.client:
            await self.client.aclose()
            self.client = None

    def _get_max_output_tokens(self, model: str, requested: Optional[int] = None) -> int:
        """Return the safe max output tokens for a model."""
        model_max = MODEL_MAX_OUTPUT.get(model, 8_192)
        if requested and requested > 0:
            return min(requested, model_max)
        return model_max

    def _trim_messages_to_context(
        self,
        messages: List[Dict[str, str]],
        model: str,
        system_tokens_estimate: int = 500,
        max_output_tokens: int = 8_192,
    ) -> List[Dict[str, str]]:
        """
        Trim conversation history to fit within the model's context window.
        Always keeps the system message and the latest user message.
        Removes oldest messages first when over limit.
        """
        context_limit = MODEL_CONTEXT_WINDOWS.get(model, 128_000)
        # Reserve space for system prompt + output
        available = context_limit - system_tokens_estimate - max_output_tokens - 500

        # Rough token estimate: 1 token ≈ 4 chars
        def estimate_tokens(text: str) -> int:
            return max(1, len(text) // 4)

        total = sum(estimate_tokens(m.get("content", "")) for m in messages)

        # Trim from the front (oldest) but always keep the last message
        while total > available and len(messages) > 1:
            removed = messages.pop(0)
            total -= estimate_tokens(removed.get("content", ""))

        return messages

    async def generate(
        self,
        messages: List[Dict[str, str]],
        system_message: Optional[str] = None,
        model: str = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        enable_web_search: bool = True,
        **kwargs,
    ) -> Dict[str, Any]:
        await self.initialize()

        model = model or settings.GROQ_MODEL
        max_output = self._get_max_output_tokens(model, max_tokens or settings.GROQ_MAX_TOKENS)

        # Build message list
        all_messages = []
        if system_message:
            all_messages.append({"role": "system", "content": system_message})

        # Trim history to fit context window
        trimmed = self._trim_messages_to_context(
            list(messages),  # copy so we don't mutate caller's list
            model=model,
            system_tokens_estimate=len(system_message or "") // 4,
            max_output_tokens=max_output,
        )
        all_messages.extend(trimmed)

        start_time = time.time()

        payload: Dict[str, Any] = {
            "model": model,
            "messages": all_messages,
            "temperature": temperature,
            "max_tokens": max_output,
        }

        # Add web search tool if enabled and model supports tool calling
        # Only add tools for larger models — 8b instant has request size limits on free tier
        if enable_web_search and model in (
            "llama-3.3-70b-versatile",
            "llama-3.1-70b-versatile",
        ):
            payload["tools"] = [WEB_SEARCH_TOOL]
            payload["tool_choice"] = "auto"

        try:
            response = await self.client.post("/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
            latency_ms = (time.time() - start_time) * 1000

            choice = data["choices"][0]
            message = choice["message"]

            # Handle tool calls (web search)
            if message.get("tool_calls"):
                return await self._handle_tool_calls(
                    tool_calls=message["tool_calls"],
                    all_messages=all_messages,
                    assistant_message=message,
                    model=model,
                    temperature=temperature,
                    max_output=max_output,
                    start_time=start_time,
                    data=data,
                )

            return {
                "content": message["content"] or "",
                "model": data["model"],
                "usage": data.get("usage", {}),
                "latency_ms": latency_ms,
                "web_search_used": False,
            }

        except httpx.HTTPStatusError as e:
            logger.error("Groq API error", status=e.response.status_code, body=e.response.text)
            raise

    async def _handle_tool_calls(
        self,
        tool_calls: List[Dict],
        all_messages: List[Dict],
        assistant_message: Dict,
        model: str,
        temperature: float,
        max_output: int,
        start_time: float,
        data: Dict,
    ) -> Dict[str, Any]:
        """Execute tool calls and get final response."""
        # Add assistant's tool call message
        all_messages.append(assistant_message)

        search_results_text = []

        for tool_call in tool_calls:
            if tool_call["function"]["name"] == "web_search":
                args = json.loads(tool_call["function"]["arguments"])
                query = args.get("query", "")
                num_results = args.get("num_results", 3)

                logger.info("Web search triggered", query=query)
                search_result = await self._perform_web_search(query, num_results)
                search_results_text.append(f"Search: {query}\n{search_result}")

                # Add tool result message
                all_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": search_result,
                })

        # Get final response with search results in context
        final_response = await self.client.post(
            "/chat/completions",
            json={
                "model": model,
                "messages": all_messages,
                "temperature": temperature,
                "max_tokens": max_output,
            },
        )
        final_response.raise_for_status()
        final_data = final_response.json()
        latency_ms = (time.time() - start_time) * 1000

        # Merge usage
        usage = data.get("usage", {})
        final_usage = final_data.get("usage", {})
        merged_usage = {
            "prompt_tokens": usage.get("prompt_tokens", 0) + final_usage.get("prompt_tokens", 0),
            "completion_tokens": final_usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0) + final_usage.get("total_tokens", 0),
        }

        return {
            "content": final_data["choices"][0]["message"]["content"] or "",
            "model": final_data["model"],
            "usage": merged_usage,
            "latency_ms": latency_ms,
            "web_search_used": True,
            "search_queries": [tc["function"]["arguments"] for tc in tool_calls],
        }

    async def _perform_web_search(self, query: str, num_results: int = 3) -> str:
        """
        Perform web search using DuckDuckGo instant answer API (no key needed).
        Falls back to a structured message if unavailable.
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # DuckDuckGo instant answer API
                response = await client.get(
                    "https://api.duckduckgo.com/",
                    params={
                        "q": query,
                        "format": "json",
                        "no_html": "1",
                        "skip_disambig": "1",
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    results = []

                    # Abstract (main answer)
                    if data.get("AbstractText"):
                        results.append(f"Summary: {data['AbstractText']}")
                        if data.get("AbstractURL"):
                            results.append(f"Source: {data['AbstractURL']}")

                    # Related topics
                    for topic in data.get("RelatedTopics", [])[:num_results]:
                        if isinstance(topic, dict) and topic.get("Text"):
                            results.append(f"- {topic['Text']}")

                    # Answer (for calculations, conversions, etc.)
                    if data.get("Answer"):
                        results.insert(0, f"Answer: {data['Answer']}")

                    if results:
                        return "\n".join(results)

            # Fallback: return a note that search was attempted
            return f"Web search for '{query}' was performed. Please provide the most accurate answer based on your training data, noting it may not reflect the very latest information."

        except Exception as e:
            logger.warning("Web search failed", error=str(e), query=query)
            return f"Web search unavailable. Answering from training data for: {query}"

    async def stream_generate(
        self,
        messages: List[Dict[str, str]],
        model: str = None,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> AsyncIterator[str]:
        await self.initialize()

        model = model or settings.GROQ_MODEL
        max_output = self._get_max_output_tokens(model, max_tokens or settings.GROQ_MAX_TOKENS)

        trimmed = self._trim_messages_to_context(list(messages), model=model, max_output_tokens=max_output)

        try:
            async with self.client.stream(
                "POST",
                "/chat/completions",
                json={
                    "model": model,
                    "messages": trimmed,
                    "stream": True,
                    "max_tokens": max_output,
                    **kwargs,
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        if line.strip() == "data: [DONE]":
                            break
                        try:
                            chunk_data = json.loads(line[6:])
                            if content := chunk_data["choices"][0].get("delta", {}).get("content"):
                                yield content
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue

        except Exception as e:
            logger.error("Stream error", error=str(e))
            yield f"Error: {str(e)}"
