import asyncio

from app.ai.graphs.router_graph import build_router_graph
from app.ai.router import RouteDecision
from app.ai.graphs.benchmarks import benchmark_results


def test_langgraph_hybrid_path_combines_sources() -> None:
    async def retrieve(_question):
        _ = _question
        return [{"filename": "manual.pdf", "page": 4, "text": "Inspect the bearing."}]

    async def complete(prompt):
        assert "Inspect the bearing." in prompt
        return "Inspect the bearing first."

    async def query_database():
        return {"data": [{"machine_code": "M-102", "total_failures": 3}]}

    class FakeSession:
        pass

    async def run():
        graph = build_router_graph(retrieve=retrieve, complete=complete, session=FakeSession(), database_executor=query_database)
        return await graph.ainvoke({"question": "M-102 overheating: what does the manual recommend?"})

    result = asyncio.run(run())
    assert result["route"] == "HYBRID"
    assert result["sources"][0]["filename"] == "manual.pdf"
    assert result["sources"][0]["page"] == 4
    assert result["answer"] == "Inspect the bearing first."


def test_database_and_fallback_paths_are_controlled() -> None:
    async def retrieve(_question):
        _ = _question
        return []

    async def complete(_prompt):
        _ = _prompt
        return "database answer"

    async def query_database():
        return {"data": [{"machine_code": "M-102", "occurrences": 3}]}

    async def run():
        graph = build_router_graph(retrieve=retrieve, complete=complete, session=object(), database_executor=query_database)
        database = await graph.ainvoke({"question": "Which machines have repeated motor failures?"})
        fallback = await graph.ainvoke({"question": "Hello"})
        return database, fallback

    database, fallback = asyncio.run(run())
    assert database["route"] == "DATABASE"
    assert database["tools_used"] == ["get_repeated_failures"]
    assert fallback["route"] == "FALLBACK"
    assert fallback["tools_used"] == []


def test_hybrid_overheating_intent_uses_motor_tool_input() -> None:
    async def retrieve(_question):
        _ = _question
        return [{"filename": "manual.pdf", "page": 1, "text": "Inspect cooling airflow."}]

    observed = []

    async def complete(_prompt):
        _ = _prompt
        return "grounded"

    async def execute(session, name, raw_input):
        _ = session
        observed.append((name, raw_input))
        return {"data": [{"machine_code": "M-102", "failure_type": raw_input["failure_type"], "occurrences": 3}]}

    import app.ai.graphs.router_graph as router_graph
    original = router_graph.execute_tool
    router_graph.execute_tool = execute
    try:
        result = asyncio.run(build_router_graph(retrieve=retrieve, complete=complete, session=object()).ainvoke({"question": "M-102 has repeated overheating failures. What should the manual recommend?"}))
    finally:
        router_graph.execute_tool = original
    assert result["route"] == "HYBRID"
    assert observed == [("get_repeated_failures", {"failure_type": "motor", "days": 365, "minimum_occurrences": 2})]


def test_unknown_route_tool_is_rejected() -> None:
    async def run():
        def route_decider(_question):
            _ = _question
            return RouteDecision(route="DATABASE", reasoning="bad", selected_tools=["execute_sql"])

        async def retrieve(_question):
            _ = _question
            return []

        async def complete(_prompt):
            _ = _prompt
            return ""

        graph = build_router_graph(retrieve=retrieve, complete=complete, session=object(), route_decider=route_decider)
        return await graph.ainvoke({"question": "anything"})

    try:
        asyncio.run(run())
    except ValueError as error:
        assert "Unknown selected tools" in str(error)
    else:
        raise AssertionError("Unknown tool selection was not rejected")


def test_route_benchmark_is_10_of_10() -> None:
    results = benchmark_results()
    assert len(results) == 10
    assert all(result["passed"] for result in results)
