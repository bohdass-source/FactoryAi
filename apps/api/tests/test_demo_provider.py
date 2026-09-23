import asyncio
import math

import pytest

from app.ai.providers import DemoProvider, ExternalProvider, get_ai_provider
from app.workers.document_processing import should_embed


def test_demo_embeddings_are_deterministic_normalized_and_distinct() -> None:
    provider = DemoProvider()
    first, second, hydraulic = asyncio.run(provider.embed_texts([
        "motor overheating cooling airflow bearing lubrication",
        "motor overheating cooling airflow bearing lubrication",
        "hydraulic pressure valve leakage",
    ]))
    assert len(first) == 1536
    assert first == second
    assert first != hydraulic
    assert math.isclose(sum(value * value for value in first), 1.0, rel_tol=1e-9)


def test_demo_completion_uses_dynamic_database_and_document_evidence() -> None:
    prompt = """Answer only from the evidence below.

DOCUMENT EVIDENCE: Inspect cooling airflow and bearing lubrication before returning the motor to service.

DATABASE EVIDENCE: {'data': [{'machine_code': 'MTR-DYNAMIC-4721', 'failure_type': 'motor', 'occurrences': 17}], 'count': 1}

Question: What should this machine inspection include?"""
    answer = asyncio.run(DemoProvider().complete(prompt))
    assert "MTR-DYNAMIC-4721" in answer
    assert "17" in answer
    assert "cooling airflow" in answer
    assert "bearing lubrication" in answer


def test_external_provider_without_key_remains_an_explicit_error(monkeypatch) -> None:
    monkeypatch.setattr("app.ai.providers.get_settings", lambda: type("Settings", (), {"llm_api_key": ""})())
    with pytest.raises(RuntimeError, match="LLM_API_KEY is not configured"):
        asyncio.run(ExternalProvider().complete("question"))


def test_provider_factory_selects_explicit_demo_mode(monkeypatch) -> None:
    monkeypatch.setattr("app.ai.providers.get_settings", lambda: type("Settings", (), {"ai_provider": "demo"})())
    assert isinstance(get_ai_provider(), DemoProvider)
    monkeypatch.setattr("app.ai.providers.get_settings", lambda: type("Settings", (), {"ai_provider": "external"})())
    assert isinstance(get_ai_provider(), ExternalProvider)


def test_document_worker_embeds_in_demo_mode_without_external_key() -> None:
    assert should_embed([object()], "demo", "")
    assert should_embed([object()], "external", "configured-key")
    assert not should_embed([object()], "external", "")
    assert not should_embed([], "demo", "")
