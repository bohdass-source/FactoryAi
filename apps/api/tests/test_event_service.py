import asyncio
import json

import httpx

from app.services import event_service


def test_event_service_posts_safe_event(monkeypatch) -> None:
    captured = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        return httpx.Response(200)

    # Use the service's injected HTTP client seam without connecting to a network.
    transport = httpx.MockTransport(handler)
    original = httpx.AsyncClient
    monkeypatch.setattr(event_service, "get_settings", lambda: type("Settings", (), {"n8n_webhook_url": "https://n8n.example/webhook", "n8n_webhook_timeout_seconds": 5.0})())
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original(transport=transport, **kwargs))
    asyncio.run(event_service.emit_event("ticket.created", {"ticket": {"priority": "critical"}, "machine": {"machine_code": "M-102"}}))
    assert captured["event"] == "ticket.created"
    assert captured["ticket"]["priority"] == "critical"


def test_event_service_disabled_does_not_call_network(monkeypatch) -> None:
    called = False
    monkeypatch.setattr(event_service, "get_settings", lambda: type("Settings", (), {"n8n_webhook_url": "", "n8n_webhook_timeout_seconds": 5.0})())

    async def run():
        nonlocal called
        called = True

    monkeypatch.setattr(event_service, "httpx", type("Httpx", (), {"AsyncClient": run})())
    asyncio.run(event_service.emit_event("ticket.created", {}))
    assert called is False


def test_event_service_swallows_http_failure(monkeypatch) -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        _ = _request
        return httpx.Response(503)

    original = httpx.AsyncClient
    monkeypatch.setattr(event_service, "get_settings", lambda: type("Settings", (), {"n8n_webhook_url": "https://n8n.example/webhook", "n8n_webhook_timeout_seconds": 5.0})())
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    asyncio.run(event_service.emit_event("ticket.created", {}))


def test_event_service_swallows_timeout(monkeypatch) -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        _ = _request
        raise httpx.ReadTimeout("timeout")

    original = httpx.AsyncClient
    monkeypatch.setattr(event_service, "get_settings", lambda: type("Settings", (), {"n8n_webhook_url": "https://n8n.example/webhook", "n8n_webhook_timeout_seconds": 5.0})())
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    asyncio.run(event_service.emit_event("ticket.created", {}))
