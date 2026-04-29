"""
Model Router - Routes requests to optimal models based on:
- Task type
- Complexity
- Speed requirements
- Cost optimization
- Availability
"""

from __future__ import annotations
import asyncio
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
import structlog

logger = structlog.get_logger(__name__)


class TaskType(Enum):
    GENERAL = "general"
    CODE = "code"
    ANALYSIS = "analysis"
    CREATIVE = "creative"
    RESEARCH = "research"
    REASONING = "reasoning"
    FAST = "fast"  # Quick responses
    VOICE = "voice"  # Real-time voice


@dataclass
class RouteDecision:
    """Decision made by the router."""
    provider: str
    model: str
    reasoning: str
    estimated_latency_ms: float
    estimated_cost: float
    confidence: float


class ModelRouter:
    """
    Intelligent model routing based on task requirements.
    """

    # Model capabilities mapping
    MODEL_CAPABILITIES = {
        # Groq models - fast
        "llama-3.1-8b-instant": {
            "speed": "fastest",
            "cost": "lowest",
            "context_length": 8192,
            "strengths": ["fast", "code", "general"],
            "weaknesses": ["reasoning", "long_context"],
        },
        "llama-3.3-70b-versatile": {
            "speed": "medium",
            "cost": "medium",
            "context_length": 128000,
            "strengths": ["reasoning", "analysis", "code"],
            "weaknesses": [],
        },
        "qwen/qwen3-32b": {
            "speed": "fast",
            "cost": "low",
            "context_length": 32000,
            "strengths": ["code", "reasoning", "multilingual"],
            "weaknesses": ["long_context"],
        },
        # OpenAI models
        "gpt-4o-mini": {
            "speed": "fast",
            "cost": "low",
            "context_length": 128000,
            "strengths": ["general", "code", "analysis"],
            "weaknesses": [],
        },
        "gpt-4o": {
            "speed": "medium",
            "cost": "high",
            "context_length": 128000,
            "strengths": ["reasoning", "analysis", "creative"],
            "weaknesses": [],
        },
        # Anthropic models
        "claude-sonnet-4-6": {
            "speed": "medium",
            "cost": "medium",
            "context_length": 200000,
            "strengths": ["reasoning", "analysis", "safety"],
            "weaknesses": [],
        },
        # Local models
        "llama3.2": {
            "speed": "varies",
            "cost": "free",
            "context_length": 128000,
            "strengths": ["privacy", "code", "general"],
            "weaknesses": ["speed depends on hardware"],
        },
        "mistral": {
            "speed": "varies",
            "cost": "free",
            "context_length": 32000,
            "strengths": ["code", "reasoning"],
            "weaknesses": [],
        },
    }

    def __init__(self, config: "Config"):
        self.config = config
        self.available_providers = self._detect_providers()
        self.preferred_provider = config.llm.provider.value if config.llm.provider else "groq"

    def _detect_providers(self) -> Dict[str, bool]:
        """Detect which providers are available."""
        import socket

        providers = {
            "groq": bool(self.config.llm.api_key and "groq" in str(self.config.llm.api_key).lower()),
            "openai": bool(self.config.llm.api_key and "sk-" in str(self.config.llm.api_key)),
            "anthropic": False,
            "ollama": self._check_local("ollama"),
            "lm_studio": self._check_local("lm_studio"),
        }

        return providers

    def _check_local(self, name: str) -> bool:
        """Check if local provider is running."""
        ports = {"ollama": 11434, "lm_studio": 1234}
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        try:
            result = sock.connect_ex(("localhost", ports.get(name, 8000)))
            return result == 0
        except:
            return False
        finally:
            sock.close()

    async def route(
        self,
        task_type: str = "general",
        complexity: float = 0.5,
        requires_reasoning: bool = False,
        prefer_speed: bool = False,
        prefer_cost: bool = False,
        max_latency_ms: float = 5000,
    ) -> str:
        """
        Route to the best model based on task requirements.

        Returns the model identifier to use.
        """
        # Handle voice specially - needs fastest response
        if task_type == "voice" or prefer_speed:
            return await self._route_for_speed()

        # Handle reasoning tasks
        if requires_reasoning or complexity > 0.7:
            return await self._route_for_reasoning()

        # Handle code tasks
        if task_type == "code":
            return await self._route_for_code()

        # Handle research/analysis
        if task_type in ("analysis", "research"):
            return await self._route_for_analysis()

        # General fallback
        return await self._route_for_general()

    async def _route_for_speed(self) -> str:
        """Route for fastest response (voice, real-time)."""
        # Prefer local models if available (zero API latency)
        if self.available_providers.get("ollama"):
            return "ollama/llama3.2"

        if self.available_providers.get("lm_studio"):
            return "lm_studio/local"

        # Fall back to Groq's fastest
        return "groq/llama-3.1-8b-instant"

    async def _route_for_reasoning(self) -> str:
        """Route for complex reasoning tasks."""
        if self.available_providers.get("anthropic"):
            return "anthropic/claude-sonnet-4-6"

        if self.available_providers.get("openai"):
            return "openai/gpt-4o"

        # Groq for reasoning if no others
        return "groq/llama-3.3-70b-versatile"

    async def _route_for_code(self) -> str:
        """Route for code tasks."""
        # Local models are great for code (privacy, speed)
        if self.available_providers.get("ollama"):
            return "ollama/llama3.2"

        # Groq's 8B is surprisingly good at code
        return "groq/llama-3.1-8b-instant"

    async def _route_for_analysis(self) -> str:
        """Route for analysis/research tasks."""
        if self.available_providers.get("openai"):
            return "openai/gpt-4o"

        if self.available_providers.get("anthropic"):
            return "anthropic/claude-sonnet-4-6"

        return "groq/llama-3.3-70b-versatile"

    async def _route_for_general(self) -> str:
        """Route for general-purpose tasks."""
        # Default to fastest/cheapest
        if self.available_providers.get("ollama"):
            return "ollama/llama3.2"

        return "groq/llama-3.1-8b-instant"

    def get_route_decision(
        self,
        task_type: str,
        complexity: float,
        **kwargs,
    ) -> RouteDecision:
        """Get detailed routing decision for debugging/analytics."""
        model = asyncio.run(self.route(task_type, complexity, **kwargs))

        caps = self.MODEL_CAPABILITIES.get(model, {})
        provider = model.split("/")[0] if "/" in model else model

        return RouteDecision(
            provider=provider,
            model=model,
            reasoning=f"Selected based on {task_type} requirements",
            estimated_latency_ms=self._estimate_latency(model),
            estimated_cost=self._estimate_cost(model),
            confidence=0.85,
        )

    def _estimate_latency(self, model: str) -> float:
        """Estimate latency in ms."""
        if "ollama" in model or "lm_studio" in model:
            return 100  # Local, depends on hardware
        if "groq" in model:
            return 500
        if "openai" in model:
            return 1500
        return 2000

    def _estimate_cost(self, model: str) -> float:
        """Estimate cost per 1M tokens in USD."""
        costs = {
            "llama-3.1-8b-instant": 0.05,
            "llama-3.3-70b-versatile": 0.70,
            "gpt-4o-mini": 0.15,
            "gpt-4o": 5.00,
            "claude-sonnet-4-6": 3.00,
        }
        return costs.get(model.split("/")[-1], 0.50)

    def get_available_models(self) -> List[Dict[str, Any]]:
        """Get list of available models with metadata."""
        models = []
        for model, caps in self.MODEL_CAPABILITIES.items():
            provider = model.split("/")[0] if "/" in model else "unknown"
            is_available = self.available_providers.get(provider, False)
            if is_available or provider == "unknown":
                models.append({
                    "model": model,
                    "provider": provider,
                    "available": is_available,
                    **caps,
                })
        return models

    def get_stats(self) -> Dict[str, Any]:
        """Get router statistics."""
        return {
            "available_providers": self.available_providers,
            "preferred_provider": self.preferred_provider,
            "models_loaded": len(self.MODEL_CAPABILITIES),
        }
