import asyncio

import pytest
from pydantic import ValidationError

from app.ai.tools import execute_tool, tool_registry
from app.ai.tools.base import READ_ONLY_TOOL_NAMES, ToolError
from app.ai.tools.schemas import FailureStatsInput


def test_registry_contains_only_expected_read_only_tools() -> None:
    expected = {"get_machine", "get_machine_history", "list_machine_failures", "search_failures", "get_repeated_failures", "get_open_tickets", "get_critical_tickets", "get_failure_statistics"}
    assert set(tool_registry) == expected
    assert set(tool_registry) == READ_ONLY_TOOL_NAMES


def test_unknown_tool_and_extra_input_are_rejected_before_handler() -> None:
    async def run() -> None:
        with pytest.raises(ToolError):
            await execute_tool(None, "execute_sql", {})
        with pytest.raises(ValidationError):
            await execute_tool(None, "get_failure_statistics", {"sql": "select 1"})

    asyncio.run(run())


def test_tool_models_have_no_arbitrary_statement_fields() -> None:
    forbidden = {"sql", "raw_sql", "statement", "command"}
    for tool in tool_registry.values():
        assert not forbidden.intersection(tool.input_model.model_fields)
    assert "query" in tool_registry["search_failures"].input_model.model_fields
    assert tool_registry["search_failures"].input_model.model_fields["query"].metadata


def test_bounds_are_enforced() -> None:
    with pytest.raises(ValidationError):
        FailureStatsInput(days=0)
    with pytest.raises(ValidationError):
        FailureStatsInput(days=366)
