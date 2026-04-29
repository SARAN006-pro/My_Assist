"""
JARVIS Agent - Main orchestration agent with multi-step execution,
verification pipelines, and autonomous task handling.
"""

from __future__ import annotations
import asyncio
import time
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime
from enum import Enum
import uuid
import structlog

from backend.core.llm_factory import LLMFactory, Message
from backend.core.context import ContextManager, ConversationContext
from backend.core.execution import ExecutionEngine, ExecutionResult
from backend.core.routing import ModelRouter
from backend.ml.intent_classifier import IntentClassifier
from backend.ml.feedback_learner import FeedbackLearner
from backend.rag.knowledge_base import KnowledgeBase
from backend.core.verification import VerificationPipeline, VerificationResult

logger = structlog.get_logger(__name__)


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    VERIFYING = "verifying"
    RETRYING = "retrying"


@dataclass
class Task:
    id: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    steps: List[Dict[str, Any]] = field(default_factory=list)
    results: List[Any] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    confidence: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    confidence: float = 0.0
    verification_passed: bool = False
    alternatives: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class Agent:
    """
    Main JARVIS Agent with:
    - Multi-step task execution
    - Verification pipelines
    - Context-aware responses
    - Learning from feedback
    - Autonomous operation mode
    """

    def __init__(
        self,
        config: "Config",
        llm_factory: Optional[LLMFactory] = None,
        context_manager: Optional[ContextManager] = None,
        knowledge_base: Optional[KnowledgeBase] = None,
    ):
        self.config = config
        self.id = str(uuid.uuid4())

        # Core components
        self.llm_factory = llm_factory or LLMFactory(config)
        self.context_manager = context_manager or ContextManager(config)
        self.knowledge_base = knowledge_base
        self.model_router = ModelRouter(config)

        # ML components
        self.intent_classifier = IntentClassifier(config)
        self.feedback_learner = FeedbackLearner(config)

        # Execution
        self.execution_engine = ExecutionEngine(config)
        self.verification_pipeline = VerificationPipeline(config)

        # State
        self.active_tasks: Dict[str, Task] = {}
        self.session_history: List[Dict[str, Any]] = []
        self.is_running = False

        # Callbacks for UI updates
        self.on_status_update: Optional[Callable] = None
        self.on_task_complete: Optional[Callable] = None

    async def initialize(self) -> None:
        """Initialize agent and all sub-components."""
        logger.info("Initializing JARVIS Agent", agent_id=self.id)

        await self.llm_factory.initialize()
        await self.context_manager.initialize()

        if self.knowledge_base:
            await self.knowledge_base.initialize()

        await self.intent_classifier.load_model()
        await self.feedback_learner.initialize()

        self.is_running = True
        logger.info("JARVIS Agent initialized successfully")

    async def process(
        self,
        user_input: str,
        context: Optional[ConversationContext] = None,
        mode: str = "auto",
    ) -> AgentResult:
        """
        Main entry point for processing user input.
        Routes through intent classification, context building,
        execution, verification, and learning.
        """
        start_time = time.time()
        task_id = str(uuid.uuid4())

        try:
            # Step 1: Intent Classification
            intent = await self.intent_classifier.classify(user_input)
            logger.debug("Intent classified", intent=intent)

            # Step 2: Build context
            if context is None:
                context = await self.context_manager.get_context()

            context.add_turn(user_input, "")

            # Step 3: Retrieve relevant knowledge
            relevant_docs = []
            if self.knowledge_base:
                relevant_docs = await self.knowledge_base.query(
                    user_input,
                    context=context,
                    max_results=5,
                )

            # Step 4: Route to appropriate model
            model = await self.model_router.route(
                task_type=intent.get("type", "general"),
                complexity=intent.get("confidence", 0.5),
                requires_reasoning=intent.get("requires_reasoning", False),
            )

            # Step 5: Generate response with context
            messages = self._build_messages(user_input, context, relevant_docs, intent)

            response = await self.llm_factory.generate(
                messages=messages,
                model=model,
                temperature=self.config.llm.temperature,
                max_tokens=self.config.llm.max_tokens,
            )

            # Step 6: Execute actions if needed
            execution_result = None
            if intent.get("requires_action", False):
                execution_result = await self.execution_engine.execute(
                    task=response.content,
                    context=context,
                    intent=intent,
                )

            # Step 7: Verification (double-check)
            verified = False
            if self.config.agent.verification_enabled:
                verification = await self.verification_pipeline.verify(
                    response=response.content,
                    context=context,
                    execution=execution_result,
                )
                verified = verification.passed
                if not verified and verification.alternatives:
                    response.content = verification.alternatives[0]

            # Step 8: Calculate confidence
            confidence = self._calculate_confidence(
                intent=intent,
                response=response,
                verification_passed=verified,
                execution=execution_result,
            )

            # Step 9: Learn from feedback
            if self.config.ml.learning_enabled:
                await self.feedback_learner.record_interaction(
                    user_input=user_input,
                    intent=intent,
                    response=response.content,
                    confidence=confidence,
                    verified=verified,
                )

            # Record in history
            self.session_history.append({
                "task_id": task_id,
                "user_input": user_input,
                "intent": intent,
                "response": response.content,
                "confidence": confidence,
                "verified": verified,
                "timestamp": datetime.now().isoformat(),
            })

            elapsed = time.time() - start_time
            logger.info(
                "Request processed",
                task_id=task_id,
                elapsed=f"{elapsed:.2f}s",
                confidence=confidence,
                verified=verified,
            )

            return AgentResult(
                success=True,
                message=response.content,
                confidence=confidence,
                verification_passed=verified,
                data={
                    "intent": intent,
                    "model_used": model,
                    "execution": execution_result,
                    "elapsed": elapsed,
                    "relevant_docs": [d.id for d in relevant_docs] if relevant_docs else [],
                },
            )

        except Exception as e:
            logger.error("Error processing request", error=str(e), task_id=task_id)
            return AgentResult(
                success=False,
                message=f"I encountered an error: {str(e)}",
                confidence=0.0,
            )

    def _build_messages(
        self,
        user_input: str,
        context: ConversationContext,
        relevant_docs: List[Any],
        intent: Dict[str, Any],
    ) -> List[Message]:
        """Build message list for LLM with context and knowledge."""
        messages = []

        # System prompt with context
        system_prompt = self._build_system_prompt(context, relevant_docs, intent)
        messages.append(Message(role="system", content=system_prompt))

        # Conversation history
        for turn in context.recent_turns(self.config.agent.context_window):
            messages.append(Message(role="user", content=turn.user_input))
            if turn.assistant_output:
                messages.append(Message(role="assistant", content=turn.assistant_output))

        # Current input
        messages.append(Message(role="user", content=user_input))

        return messages

    def _build_system_prompt(
        self,
        context: ConversationContext,
        relevant_docs: List[Any],
        intent: Dict[str, Any],
    ) -> str:
        """Build dynamic system prompt based on context."""
        prompt_parts = [
            "You are JARVIS, an advanced AI assistant with the following capabilities:",
            "- Multilingual conversation support",
            "- Code analysis, generation, and learning",
            "- File and document management",
            "- Web search and information retrieval",
            "- System control and automation",
            "- Voice interaction with speech synthesis",
            "- Privacy-first design with local processing options",
        ]

        # Add user preferences if available
        if context.user_preferences:
            prefs = context.user_preferences
            if prefs.get("language"):
                prompt_parts.append(f"\nPreferred language: {prefs['language']}")
            if prefs.get("personality"):
                prompt_parts.append(f"\nPersonality mode: {prefs['personality']}")

        # Add relevant knowledge if available
        if relevant_docs:
            prompt_parts.append("\nRelevant knowledge from your knowledge base:")
            for doc in relevant_docs[:3]:
                prompt_parts.append(f"- {doc.content[:200]}...")

        # Add current context
        prompt_parts.append(f"\nCurrent time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return "\n".join(prompt_parts)

    def _calculate_confidence(
        self,
        intent: Dict[str, Any],
        response: Any,
        verification_passed: bool,
        execution: Optional[ExecutionResult],
    ) -> float:
        """Calculate overall confidence score for the response."""
        base_confidence = intent.get("confidence", 0.5)

        # Boost for verification
        if verification_passed:
            base_confidence *= 1.2

        # Boost for successful execution
        if execution and execution.success:
            base_confidence *= 1.1

        # Cap at 1.0
        return min(base_confidence, 1.0)

    async def run_autonomous_task(self, task_description: str) -> AgentResult:
        """Run a task autonomously without user interaction."""
        task = Task(
            id=str(uuid.uuid4()),
            description=task_description,
            status=TaskStatus.RUNNING,
        )
        self.active_tasks[task.id] = task

        try:
            # Decompose task into steps
            decomposition = await self._decompose_task(task_description)
            task.steps = decomposition

            # Execute each step
            for i, step in enumerate(decomposition):
                task.status = TaskStatus.RUNNING
                result = await self.process(step, mode="autonomous")

                if result.success:
                    task.results.append(result)
                else:
                    task.errors.append(f"Step {i} failed: {result.message}")

            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()

            return AgentResult(
                success=len(task.errors) == 0,
                message=f"Autonomous task completed: {task_description}",
                data={"task_id": task.id, "steps": len(decomposition)},
            )

        except Exception as e:
            task.status = TaskStatus.FAILED
            task.errors.append(str(e))
            return AgentResult(success=False, message=str(e))

    async def _decompose_task(self, task: str) -> List[str]:
        """Decompose a complex task into smaller steps."""
        messages = [
            Message(
                role="system",
                content="You are a task decomposition assistant. Break down the following task into clear, sequential steps. Return only a JSON array of step descriptions.",
            ),
            Message(role="user", content=f"Decompose this task: {task}"),
        ]

        response = await self.llm_factory.generate(
            messages=messages,
            temperature=0.3,
            max_tokens=1000,
        )

        import json
        try:
            steps = json.loads(response.content)
            return steps if isinstance(steps, list) else [task]
        except:
            return [task]

    def get_status(self) -> Dict[str, Any]:
        """Get current agent status."""
        return {
            "agent_id": self.id,
            "is_running": self.is_running,
            "active_tasks": len(self.active_tasks),
            "session_history_size": len(self.session_history),
            "models_available": self.model_router.get_available_models(),
        }

    async def shutdown(self) -> None:
        """Graceful shutdown."""
        logger.info("Shutting down JARVIS Agent")
        self.is_running = False

        for task in self.active_tasks.values():
            if task.status == TaskStatus.RUNNING:
                task.status = TaskStatus.FAILED

        await self.llm_factory.cleanup()
        await self.context_manager.save()
