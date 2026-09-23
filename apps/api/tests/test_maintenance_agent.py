import asyncio
from uuid import uuid4

import pytest

from app.ai.graphs.maintenance_agent import build_maintenance_agent
from app.schemas.agent import AgentRecommendation, AgentRequest


def test_fixed_maintenance_workflow_returns_structured_m102_recommendation(monkeypatch) -> None:
    calls = []
    document_id = uuid4()
    chunk_id = uuid4()

    async def fake_tool(_session, name, params):
        _ = (_session, params)
        calls.append(name)
        if name == "get_machine":
            return {"data": [{"id": str(uuid4()), "machine_code": "M-102", "name": "Motor 102", "type": "cnc_mill", "location": "Hall 1", "manufacturer": "FactoryAI", "model": "NX-102", "status": "offline"}], "count": 1}
        if name == "get_machine_history":
            return {"data": [{"machine_code": "M-102", "failures": [{"title": "Motor overheating"}], "tickets": []}], "count": 1}
        if name == "list_machine_failures":
            return {"data": [{"title": "Motor overheating", "failure_type": "motor", "severity": "high", "detected_at": "2026-09-01T00:00:00+00:00"}] * 3, "count": 3}
        if name == "get_open_tickets":
            return {"data": [{"title": "Inspect motor", "priority": "critical", "status": "open"}], "count": 1}
        raise AssertionError(f"unexpected tool {name}")

    async def retrieve(_question):
        _ = _question
        return [{"id": str(chunk_id), "chunk_id": str(chunk_id), "document_id": str(document_id), "filename": "motor-manual.pdf", "page": 7, "chunk_index": 1, "score": 0.92, "text": "Inspect motor bearings before restart."}]

    async def fake_generate(_prompt):
        _ = _prompt
        return AgentRecommendation(summary="Inspect the motor before restart.", possible_causes=["Recurring motor overheating pattern"], evidence=[], recommended_actions=["Inspect bearings and cooling airflow."], priority="critical", sources=[],)

    monkeypatch.setattr("app.ai.graphs.maintenance_agent.execute_tool", fake_tool)

    async def run():
        graph = build_maintenance_agent(session=object(), user_id=uuid4(), retrieve=retrieve, generate=fake_generate)
        return await graph.ainvoke(AgentRequest(machine_code="M-102", problem_description="Repeated motor overheating", symptoms=["high temperature"]).model_dump())

    result = asyncio.run(run())
    recommendation = result["recommendation"]
    assert recommendation["priority"] == "critical"
    assert recommendation["sources"][0]["filename"] == "motor-manual.pdf"
    assert calls == ["get_machine", "get_machine_history", "list_machine_failures", "get_open_tickets"]


def test_insufficient_evidence_is_safe(monkeypatch) -> None:
    async def fake_tool(_session, name, _params):
        _ = (_session, _params)
        if name == "get_machine":
            return {"data": [{"id": str(uuid4()), "machine_code": "M-200"}], "count": 1}
        if name == "get_machine_history":
            return {"data": [], "count": 0}
        if name == "list_machine_failures":
            return {"data": [], "count": 0}
        if name == "get_open_tickets":
            return {"data": [], "count": 0}
        raise AssertionError(name)

    async def no_docs(_question):
        _ = _question
        return []

    monkeypatch.setattr("app.ai.graphs.maintenance_agent.execute_tool", fake_tool)

    async def run():
        graph = build_maintenance_agent(session=object(), user_id=uuid4(), retrieve=no_docs, generate=None)
        return await graph.ainvoke(AgentRequest(machine_code="M-200", problem_description="Unknown intermittent issue").model_dump())

    result = asyncio.run(run())
    assert result["recommendation"]["priority"] == "low"
    assert "Insufficient data" in result["recommendation"]["summary"]
    assert result["recommendation"]["sources"] == []


def test_unknown_machine_stops_fixed_workflow(monkeypatch) -> None:
    calls = []

    async def missing(_session, name, _params):
        _ = (_session, _params)
        calls.append(name)
        return {"data": [], "count": 0}

    monkeypatch.setattr("app.ai.graphs.maintenance_agent.execute_tool", missing)

    async def run():
        async def no_docs(_question):
            _ = _question
            return []

        graph = build_maintenance_agent(session=object(), user_id=uuid4(), retrieve=no_docs, generate=None)
        return await graph.ainvoke(AgentRequest(machine_code="M-404", problem_description="Unknown machine problem").model_dump())

    with pytest.raises(LookupError):
        asyncio.run(run())
    assert calls == ["get_machine"]
