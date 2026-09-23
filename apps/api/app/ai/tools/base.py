from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel


class ToolError(ValueError):
    pass


READ_ONLY_TOOL_NAMES = frozenset({
    "get_machine", "get_machine_history", "list_machine_failures", "search_failures",
    "get_repeated_failures", "get_open_tickets", "get_critical_tickets", "get_failure_statistics",
})


class ToolDef:
    def __init__(self, name: str, description: str, input_model: type[BaseModel], fn: Callable[..., Awaitable[dict[str, Any]]]):
        self.name = name
        self.description = description
        self.input_model = input_model
        self.fn = fn


tool_registry: dict[str, ToolDef] = {}


async def execute_tool(session: Any, name: str, raw_input: dict[str, Any]) -> dict[str, Any]:
    if name not in READ_ONLY_TOOL_NAMES:
        raise ToolError(f"Unknown tool: {name}")
    tool = tool_registry.get(name)
    if tool is None:
        raise ToolError(f"Unknown tool: {name}")
    params = tool.input_model.model_validate(raw_input)
    return await tool.fn(session, params)
