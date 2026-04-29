"""
Groq Service - LLM API Integration
"""

from typing import List, Dict, Any, Optional, AsyncIterator
import httpx
import structlog
import time

from app.core.config import settings

logger = structlog.get_logger(__name__)


class GroqService:
    """
    Groq API client with:
    - Chat completion
    - Streaming support
    - Rate limiting
    - Fallback handling
    """

    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.client: Optional[httpx.AsyncClient] = None

    async def initialize(self):
        """Initialize HTTP client."""
        if not self.client:
            self.client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=120.0,
            )

    async def close(self):
        """Close HTTP client."""
        if self.client:
            await self.client.aclose()
            self.client = None

    async def generate(
        self,
        messages: List[Dict[str, str]],
        system_message: Optional[str] = None,
        model: str = "llama-3.1-8b-instant",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Generate chat completion.
        """
        await self.initialize()

        # Build message list
        all_messages = []
        if system_message:
            all_messages.append({"role": "system", "content": system_message})
        all_messages.extend(messages)

        start_time = time.time()

        try:
            response = await self.client.post(
                "/chat/completions",
                json={
                    "model": model,
                    "messages": all_messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    **kwargs,
                },
            )
            response.raise_for_status()

            data = response.json()
            latency_ms = (time.time() - start_time) * 1000

            return {
                "content": data["choices"][0]["message"]["content"],
                "model": data["model"],
                "usage": data.get("usage", {}),
                "latency_ms": latency_ms,
            }

        except httpx.HTTPStatusError as e:
            logger.error("Groq API error", status=e.response.status_code, error=str(e))
            raise

    async def stream_generate(
        self,
        messages: List[Dict[str, str]],
        model: str = "llama-3.1-8b-instant",
        **kwargs,
    ) -> AsyncIterator[str]:
        """
        Stream chat completion.
        """
        await self.initialize()

        all_messages = messages.copy()

        try:
            async with self.client.stream(
                "POST",
                "/chat/completions",
                json={
                    "model": model,
                    "messages": all_messages,
                    "stream": True,
                    **kwargs,
                },
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        if line.strip() == "data: [DONE]":
                            break
                        import json
                        data = json.loads(line[6:])
                        if content := data["choices"][0].get("delta", {}).get("content"):
                            yield content

        except Exception as e:
            logger.error("Stream error", error=str(e))
            yield f"Error: {str(e)}"
