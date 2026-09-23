import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.base import Document, DocumentChunk, DocumentStatus, Machine, MachineStatus, User


def register(client, email: str) -> None:
    response = client.post("/api/v1/auth/register", json={"email": email, "full_name": "Assistant User", "password": "factoryai-test-password"})
    assert response.status_code == 201


def login(client, email: str) -> None:
    assert client.post("/api/v1/auth/login", data={"username": email, "password": "factoryai-test-password"}).status_code == 200


def test_conversation_flow_ownership_metadata_and_delete(client, monkeypatch) -> None:
    register(client, "conversation-owner@factoryai.example")
    login(client, "conversation-owner@factoryai.example")
    created = client.post("/api/v1/ai/conversations", json={})
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    async def fake_router(_session, _user_id, question, history):
        _ = (_session, _user_id)
        assert question == "Which machines have repeated motor failures?"
        assert history == []
        return {"answer": "M-102 has repeated motor failures.", "route": "DATABASE", "tools_used": ["get_repeated_failures"], "sources": []}

    monkeypatch.setattr("app.services.assistant_service.run_assistant_graph", fake_router)
    response = client.post(f"/api/v1/ai/conversations/{conversation_id}/messages", json={"content": "Which machines have repeated motor failures?"})
    assert response.status_code == 200
    assert response.json()["route"] == "DATABASE"
    assert response.json()["tools_used"] == ["get_repeated_failures"]

    detail = client.get(f"/api/v1/ai/conversations/{conversation_id}")
    assert detail.status_code == 200
    assert [message["role"] for message in detail.json()["messages"]] == ["user", "assistant"]
    assert detail.json()["messages"][1]["tools_used"] == ["get_repeated_failures"]
    assert client.get("/api/v1/ai/conversations").json()[0]["id"] == conversation_id

    client.cookies.clear()
    register(client, "conversation-other@factoryai.example")
    login(client, "conversation-other@factoryai.example")
    assert client.get(f"/api/v1/ai/conversations/{conversation_id}").status_code == 404
    assert client.get(f"/api/v1/ai/conversations/{conversation_id}/messages").status_code == 404
    assert client.post(f"/api/v1/ai/conversations/{conversation_id}/messages", json={"content": "private"}).status_code == 404
    assert client.delete(f"/api/v1/ai/conversations/{conversation_id}").status_code == 404


def test_router_failure_persists_user_message_only(client, monkeypatch) -> None:
    register(client, "conversation-failure@factoryai.example")
    login(client, "conversation-failure@factoryai.example")
    conversation_id = client.post("/api/v1/ai/conversations", json={"title": "Failure test"}).json()["id"]

    async def fail(_session, _user_id, _question, _history):
        _ = (_session, _user_id, _question, _history)
        raise TimeoutError("provider timeout")

    monkeypatch.setattr("app.services.assistant_service.run_assistant_graph", fail)
    response = client.post(f"/api/v1/ai/conversations/{conversation_id}/messages", json={"content": "What should I inspect?"})
    assert response.status_code == 503
    messages = client.get(f"/api/v1/ai/conversations/{conversation_id}/messages").json()
    assert [message["role"] for message in messages] == ["user"]

    assert client.delete(f"/api/v1/ai/conversations/{conversation_id}").status_code == 204
    assert client.get(f"/api/v1/ai/conversations/{conversation_id}").status_code == 404


def test_rag_and_hybrid_metadata_survive_reload(client, monkeypatch) -> None:
    register(client, "conversation-metadata@factoryai.example")
    login(client, "conversation-metadata@factoryai.example")
    conversation_id = client.post("/api/v1/ai/conversations", json={}).json()["id"]
    observed_history = []

    async def fake_router(_session, _user_id, question, history):
        _ = (_session, _user_id)
        observed_history.append(history)
        if "M-102" in question:
            return {"answer": "Use history and manual evidence.", "route": "HYBRID", "tools_used": ["get_repeated_failures"], "sources": [{"filename": "manual.pdf", "page": 4}]}
        return {"answer": "Inspect the bearing.", "route": "RAG", "tools_used": [], "sources": [{"filename": "manual.pdf", "page": 4}]}

    monkeypatch.setattr("app.services.assistant_service.run_assistant_graph", fake_router)
    assert client.post(f"/api/v1/ai/conversations/{conversation_id}/messages", json={"content": "What does the manual recommend?"}).status_code == 200
    assert client.post(f"/api/v1/ai/conversations/{conversation_id}/messages", json={"content": "M-102 history and manual: inspect what first?"}).status_code == 200
    detail = client.get(f"/api/v1/ai/conversations/{conversation_id}").json()
    assistant_messages = [message for message in detail["messages"] if message["role"] == "assistant"]
    assert [message["route"] for message in assistant_messages] == ["RAG", "HYBRID"]
    assert assistant_messages[0]["sources"] == [{"filename": "manual.pdf", "page": 4}]
    assert assistant_messages[1]["tools_used"] == ["get_repeated_failures"]
    assert len(observed_history[1]) <= 10


def test_maintenance_agent_does_not_use_foreign_document(client, db_engine, monkeypatch) -> None:
    register(client, "agent-doc-owner@factoryai.example")
    login(client, "agent-doc-owner@factoryai.example")

    async def seed_private_document():
        factory = async_sessionmaker(db_engine, expire_on_commit=False)
        async with factory() as session:
            owner = await session.scalar(select(User).where(User.email == "agent-doc-owner@factoryai.example"))
            machine = Machine(machine_code="M-901", name="Agent Test Machine", machine_type="pump", manufacturer="FactoryAI", model="AG-901", location="Hall 9", status=MachineStatus.ACTIVE)
            session.add(machine)
            await session.flush()
            document = Document(filename="private-agent-manual.pdf", document_type="maintenance_manual", machine_id=machine.id, uploaded_by=owner.id, processing_status=DocumentStatus.READY, chunk_count=1, file_path="uploads/private-agent-manual.pdf", file_size=10)
            session.add(document)
            await session.flush()
            session.add(DocumentChunk(document_id=document.id, page=2, chunk_index=0, text="PRIVATE AGENT PROCEDURE", embedding=[1.0] + [0.0] * 1535))
            await session.commit()

    asyncio.run(seed_private_document())
    client.cookies.clear()
    register(client, "agent-doc-other@factoryai.example")
    login(client, "agent-doc-other@factoryai.example")

    async def embeddings(_texts):
        _ = _texts
        return [[1.0] + [0.0] * 1535]

    monkeypatch.setattr("app.ai.graphs.maintenance_agent.embed_texts", embeddings)
    response = client.post("/api/v1/ai/agent/maintenance", json={"machine_code": "M-901", "problem_description": "Unknown pump issue", "symptoms": []})
    assert response.status_code == 200
    payload = response.json()
    assert payload["sources"] == []
    assert "PRIVATE AGENT PROCEDURE" not in str(payload)
