"""
LLM Factory - Unified interface for multiple LLM providers
with automatic routing, fallback, and cost optimization.
"""

from __future__ import annotations
import asyncio
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from abc import ABC, abstractmethod
import httpx
import os
import json
import structlog

logger = structlog.get_logger(__name__)


class LLMProvider(Enum):
    GROQ = "groq"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    LM_STUDIO = "lm_studio"
    LOCAL = "local"


@dataclass
class Message:
    role: str
    content: str
    name: Optional[str] = None


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: LLMProvider
    usage: Dict[str, int] = field(default_factory=dict)
    latency_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers."""

    def __init__(self, config: "Config"):
        self.config = config

    @abstractmethod
    async def generate(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        pass

    @abstractmethod
    async def initialize(self) -> None:
        pass

    async def cleanup(self) -> None:
        pass


class GroqProvider(BaseLLMProvider):
    """Groq API provider - fast inference."""

    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(self, config: "Config"):
        super().__init__(config)
        self.client: Optional[httpx.AsyncClient] = None
        self.api_key = config.llm.api_key
        self.model = config.llm.model_name

    async def initialize(self) -> None:
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        )

    async def generate(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        import time
        start = time.time()

        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs,
        }

        response = await self.client.post("/chat/completions", json=payload)
        response.raise_for_status()

        data = response.json()
        latency = (time.time() - start) * 1000

        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            model=data["model"],
            provider=LLMProvider.GROQ,
            usage=data.get("usage", {}),
            latency_ms=latency,
        )

    async def cleanup(self) -> None:
        if self.client:
            await self.client.aclose()


class OpenAIProvider(BaseLLMProvider):
    """OpenAI API provider."""

    BASE_URL = "https://api.openai.com/v1"

    def __init__(self, config: "Config"):
        super().__init__(config)
        self.client: Optional[httpx.AsyncClient] = None
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.model = "gpt-4o-mini"

    async def initialize(self) -> None:
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        )

    async def generate(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        import time
        start = time.time()

        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs,
        }

        response = await self.client.post("/chat/completions", json=payload)
        response.raise_for_status()

        data = response.json()
        latency = (time.time() - start) * 1000

        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            model=data["model"],
            provider=LLMProvider.OPENAI,
            usage=data.get("usage", {}),
            latency_ms=latency,
        )

    async def cleanup(self) -> None:
        if self.client:
            await self.client.aclose()


class OllamaProvider(BaseLLMProvider):
    """Ollama local model provider."""

    def __init__(self, config: "Config"):
        super().__init__(config)
        self.client: Optional[httpx.AsyncClient] = None
        self.base_url = config.llm.base_url or "http://localhost:11434"
        self.model = config.llm.model_name or "llama3.2"

    async def initialize(self) -> None:
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=180.0)

    async def generate(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        import time
        start = time.time()

        # Convert messages to Ollama format
        ollama_messages = [{"role": m.role, "content": m.content} for m in messages]

        payload = {
            "model": self.model,
            "messages": ollama_messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

        response = await self.client.post("/api/chat", json=payload)
        response.raise_for_status()

        data = response.json()
        latency = (time.time() - start) * 1000

        return LLMResponse(
            content=data["message"]["content"],
            model=self.model,
            provider=LLMProvider.OLLAMA,
            latency_ms=latency,
        )

    async def cleanup(self) -> None:
        if self.client:
            await self.client.aclose()


class LMStudioProvider(BaseLLMProvider):
    """LM Studio local provider."""

    def __init__(self, config: "Config"):
        super().__init__(config)
        self.client: Optional[httpx.AsyncClient] = None
        self.base_url = config.llm.base_url or "http://localhost:1234/v1"
        self.model = config.llm.model_name or "local-model"

    async def initialize(self) -> None:
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=180.0)

    async def generate(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        import time
        start = time.time()

        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        response = await self.client.post("/chat/completions", json=payload)
        response.raise_for_status()

        data = response.json()
        latency = (time.time() - start) * 1000

        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            model=data.get("model", self.model),
            provider=LLMProvider.LM_STUDIO,
            usage=data.get("usage", {}),
            latency_ms=latency,
        )

    async def cleanup(self) -> None:
        if self.client:
            await self.client.aclose()


class LLMFactory:
    """
    Factory for managing multiple LLM providers with:
    - Automatic provider selection
    - Fallback routing
    - Cost optimization
    - Latency-based routing
    """

    def __init__(self, config: "Config"):
        self.config = config
        self.providers: Dict[LLMProvider, BaseLLMProvider] = {}
        self.active_provider: Optional[BaseLLMProvider] = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize all available providers."""
        provider_config = self.config.llm.provider

        # Initialize requested provider
        if provider_config == LLMProvider.GROQ or self.config.llm.api_key:
            if self.config.llm.api_key and "groq" in str(self.config.llm.api_key).lower():
                self.providers[LLMProvider.GROQ] = GroqProvider(self.config)
                await self.providers[LLMProvider.GROQ].initialize()

        if os.getenv("OPENAI_API_KEY"):
            self.providers[LLMProvider.OPENAI] = OpenAIProvider(self.config)
            await self.providers[LLMProvider.OPENAI].initialize()

        # Local providers
        if self._check_local_provider("ollama"):
            self.providers[LLMProvider.OLLAMA] = OllamaProvider(self.config)
            await self.providers[LLMProvider.OLLAMA].initialize()

        if self._check_local_provider("lm_studio"):
            self.providers[LLMProvider.LM_STUDIO] = LMStudioProvider(self.config)
            await self.providers[LLMProvider.LM_STUDIO].initialize()

        # Set active provider
        if provider_config in self.providers:
            self.active_provider = self.providers[provider_config]
        elif self.providers:
            # Fallback to first available
            self.active_provider = next(iter(self.providers.values()))
        else:
            raise RuntimeError("No LLM providers available")

        self._initialized = True
        logger.info("LLM Factory initialized", providers=list(self.providers.keys()))

    def _check_local_provider(self, name: str) -> bool:
        """Check if a local provider is running."""
        import socket
        ports = {"ollama": 11434, "lm_studio": 1234}
        port = ports.get(name, 8000)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(("localhost", port))
        sock.close()
        return result == 0

    async def generate(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        provider: Optional[LLMProvider] = None,
        **kwargs,
    ) -> LLMResponse:
        """Generate response using specified or auto-selected provider."""

        if not self._initialized:
            await self.initialize()

        # Try specified provider first
        if provider and provider in self.providers:
            try:
                return await self.providers[provider].generate(
                    messages, temperature, max_tokens, **kwargs
                )
            except Exception as e:
                logger.warning(f"Provider {provider} failed, falling back", error=str(e))

        # Try active provider
        if self.active_provider:
            try:
                return await self.active_provider.generate(
                    messages, temperature, max_tokens, **kwargs
                )
            except Exception as e:
                logger.warning(f"Active provider failed, trying fallbacks", error=str(e))

        # Try all available providers
        for prov_name, prov in self.providers.items():
            if prov != self.active_provider:
                try:
                    result = await prov.generate(messages, temperature, max_tokens, **kwargs)
                    self.active_provider = prov  # Promote to active
                    return result
                except Exception as e:
                    logger.debug(f"Provider {prov_name} failed", error=str(e))

        raise RuntimeError("All LLM providers failed")

    def get_available_providers(self) -> List[LLMProvider]:
        """Get list of available providers."""
        return list(self.providers.keys())

    async def cleanup(self) -> None:
        """Cleanup all providers."""
        for prov in self.providers.values():
            await prov.cleanup()
