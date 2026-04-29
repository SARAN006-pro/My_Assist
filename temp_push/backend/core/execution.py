"""
Execution Engine - Handles tool execution, parallel tasks,
retry logic, and autonomous multi-step workflows.
"""

from __future__ import annotations
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable, Type
from enum import Enum
import structlog
import uuid
from concurrent.futures import ThreadPoolExecutor

logger = structlog.get_logger(__name__)


class ExecutionStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


@dataclass
class ExecutionResult:
    """Result of a tool execution."""
    success: bool
    output: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    tool_name: str = ""
    retries: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolDefinition:
    """Definition of an executable tool."""
    name: str
    description: str
    category: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    handler: Callable
    requires_confirmation: bool = False
    requires_permission: List[str] = field(default_factory=list)
    timeout: int = 30
    retry_count: int = 3
    tags: List[str] = field(default_factory=list)


class ToolRegistry:
    """Registry for all available tools."""

    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        """Register a new tool."""
        self._tools[tool.name] = tool
        logger.debug("Tool registered", name=tool.name, category=tool.category)

    def unregister(self, name: str) -> None:
        """Unregister a tool."""
        if name in self._tools:
            del self._tools[name]

    def get(self, name: str) -> Optional[ToolDefinition]:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self, category: Optional[str] = None) -> List[ToolDefinition]:
        """List all tools, optionally filtered by category."""
        tools = list(self._tools.values())
        if category:
            tools = [t for t in tools if t.category == category]
        return tools

    def get_categories(self) -> List[str]:
        """Get all tool categories."""
        return list(set(t.category for t in self._tools.values()))

    def search(self, query: str) -> List[ToolDefinition]:
        """Search tools by name, description, or tags."""
        query_lower = query.lower()
        results = []
        for tool in self._tools.values():
            if query_lower in tool.name.lower():
                results.append(tool)
            elif query_lower in tool.description.lower():
                results.append(tool)
            elif any(query_lower in tag.lower() for tag in tool.tags):
                results.append(tool)
        return results


class ExecutionEngine:
    """
    Handles execution of tools and autonomous task workflows.
    """

    def __init__(self, config: "Config"):
        self.config = config
        self.registry = ToolRegistry()
        self._executor = ThreadPoolExecutor(max_workers=10)
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._results_cache: Dict[str, ExecutionResult] = {}
        self._initialize_default_tools()

    def _initialize_default_tools(self) -> None:
        """Initialize default built-in tools."""
        # File tools
        from backend.tools.file_tools import FileTools
        FileTools.register(self.registry)

        # Web tools
        from backend.tools.web_tools import WebTools
        WebTools.register(self.registry)

        # System tools
        from backend.tools.system_tools import SystemTools
        SystemTools.register(self.registry)

        # Code tools
        from backend.tools.code_tools import CodeTools
        CodeTools.register(self.registry)

        logger.info("Default tools initialized", count=len(self.registry.list_tools()))

    async def execute(
        self,
        task: str,
        context: "ConversationContext",
        intent: Dict[str, Any],
        parallel: bool = False,
    ) -> Optional[ExecutionResult]:
        """
        Execute a task based on intent and context.
        Determines which tools to use and executes them.
        """
        task_id = str(uuid.uuid4())
        logger.info("Executing task", task_id=task_id, task=task[:100])

        # Determine which tools to use based on intent
        tools_to_use = self._determine_tools(intent)

        if not tools_to_use:
            logger.debug("No tools needed for task", task_id=task_id)
            return None

        if parallel:
            return await self._execute_parallel(task_id, tools_to_use, context)
        else:
            return await self._execute_sequential(task_id, tools_to_use, context)

    def _determine_tools(self, intent: Dict[str, Any]) -> List[str]:
        """Determine which tools to use based on intent."""
        intent_type = intent.get("type", "general")
        required_actions = intent.get("actions", [])

        tool_mapping = {
            "file_read": ["read_file", "list_directory"],
            "file_write": ["write_file"],
            "file_search": ["search_files"],
            "web_search": ["search_web"],
            "web_fetch": ["fetch_page"],
            "code_run": ["run_code", "run_shell"],
            "code_analyze": ["analyze_code"],
            "system_info": ["get_system_info"],
            "system_control": ["open_app", "close_app", "screenshot"],
            "clipboard": ["clipboard_get", "clipboard_set"],
            "schedule": ["create_reminder", "list_reminders"],
        }

        tools = set()
        for action in required_actions:
            if action in tool_mapping:
                tools.update(tool_mapping[action])

        # Fallback based on type
        if not tools and intent_type in tool_mapping:
            tools.update(tool_mapping[intent_type])

        return list(tools)

    async def _execute_sequential(
        self,
        task_id: str,
        tool_names: List[str],
        context: "ConversationContext",
    ) -> ExecutionResult:
        """Execute tools sequentially."""
        results = []
        errors = []

        for tool_name in tool_names:
            tool = self.registry.get(tool_name)
            if not tool:
                errors.append(f"Tool not found: {tool_name}")
                continue

            result = await self._execute_tool(tool, context)
            results.append(result)

            if not result.success:
                errors.append(f"{tool_name}: {result.error}")

        all_success = all(r.success for r in results)

        return ExecutionResult(
            success=all_success,
            output=results,
            error="; ".join(errors) if errors else None,
            tool_name=", ".join(tool_names),
        )

    async def _execute_parallel(
        self,
        task_id: str,
        tool_names: List[str],
        context: "ConversationContext",
    ) -> ExecutionResult:
        """Execute tools in parallel."""
        tasks = []

        for tool_name in tool_names:
            tool = self.registry.get(tool_name)
            if tool:
                tasks.append(self._execute_tool(tool, context))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        success_count = sum(1 for r in results if isinstance(r, ExecutionResult) and r.success)

        return ExecutionResult(
            success=success_count == len(results),
            output=results,
            tool_name=", ".join(tool_names),
        )

    async def _execute_tool(
        self,
        tool: ToolDefinition,
        context: "ConversationContext",
        params: Optional[Dict[str, Any]] = None,
    ) -> ExecutionResult:
        """Execute a single tool with retry logic."""
        import time
        start_time = time.time()
        last_error = None

        for attempt in range(tool.retry_count + 1):
            try:
                # Run in executor to avoid blocking
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    self._executor,
                    lambda: tool.handler(context, params or {}),
                )

                duration = (time.time() - start_time) * 1000
                return ExecutionResult(
                    success=True,
                    output=result,
                    duration_ms=duration,
                    tool_name=tool.name,
                    retries=attempt,
                )

            except Exception as e:
                last_error = str(e)
                logger.warning(
                    "Tool execution failed",
                    tool=tool.name,
                    attempt=attempt + 1,
                    error=last_error,
                )

                if attempt < tool.retry_count:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff

        duration = (time.time() - start_time) * 1000
        return ExecutionResult(
            success=False,
            error=last_error,
            duration_ms=duration,
            tool_name=tool.name,
            retries=tool.retry_count,
        )

    async def execute_autonomous(
        self,
        task: str,
        max_steps: int = 10,
    ) -> List[ExecutionResult]:
        """
        Execute a complex autonomous task with multiple steps.
        Uses LLM to decompose task and execute.
        """
        from backend.core.llm_factory import Message

        # First decompose the task
        decomposition = await self._decompose_task(task)
        results = []

        for i, step in enumerate(decomposition[:max_steps]):
            logger.info(f"Autonomous step {i+1}/{len(decomposition[:max_steps])}", step=step[:100])

            # Execute step
            step_result = await self.execute(
                task=step,
                context=await self._get_context(),
                intent={"type": "general", "actions": []},
            )

            results.append(step_result)

            if step_result and not step_result.success:
                logger.warning("Autonomous step failed", step=i+1)
                # Continue despite failure unless critical

        return results

    async def _decompose_task(self, task: str) -> List[str]:
        """Decompose complex task into steps."""
        # This would use LLM - simplified here
        return [task]  # Placeholder

    async def _get_context(self):
        """Get default context for execution."""
        from backend.core.context import ConversationContext
        return ConversationContext(user_id="system")

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get all tool schemas for LLM function calling."""
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.input_schema,
            }
            for tool in self.registry.list_tools()
        ]

    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a running task."""
        if task_id in self._running_tasks:
            self._running_tasks[task_id].cancel()
            del self._running_tasks[task_id]
            return True
        return False
