import asyncio
from unittest.mock import AsyncMock

import pytest

from app.ai.graphs.router_graph import build_router_graph
from app.ai.router import classify_question
from app.ai.tools import tool_registry
from app.ai.tools.schemas import MachineFailureInput


@pytest.mark.parametrize(
    ("question", "expected_route", "expected_code"),
    [
        ("M-102: what does the manual recommend?", "HYBRID", "M-102"),
        ("Show failures for M-102.", "DATABASE", "M-102"),
        ("Check (m-102) history", "DATABASE", "M-102"),
        ("History for M-007 please", "DATABASE", "M-007"),
    ],
)
def test_machine_code_reaches_failure_lookup(
    monkeypatch: pytest.MonkeyPatch, question: str, expected_route: str, expected_code: str
) -> None:
    # Stub only the SQL handler so the graph still builds and validates the tool input.
    lookup = AsyncMock(return_value={"data": [], "count": 0})
    monkeypatch.setattr(tool_registry["list_machine_failures"], "fn", lookup)
    session = object()
    graph = build_router_graph(
        session=session, retrieve=AsyncMock(return_value=[]), complete=AsyncMock(return_value="OK")
    )

    result = asyncio.run(graph.ainvoke({"question": question}))

    assert result["route"] == expected_route
    lookup.assert_awaited_once_with(
        session, MachineFailureInput(machine_code=expected_code, days=90, limit=20)
    )


def test_partial_machine_codes_do_not_trigger_database_queries() -> None:
    for token in ("XM-102", "M-102X", "M-102_3", "M-"):
        decision = classify_question(f"What does the manual say about {token}?")
        assert decision.route == "RAG", token
        assert decision.selected_tools == [], token
