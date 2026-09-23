import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.base import Document, DocumentChunk, DocumentStatus, User
from app.core.config import get_settings


def register(client, email: str) -> None:
    response = client.post("/api/v1/auth/register", json={"email": email, "full_name": email.split("@")[0], "password": "factoryai-test-password"})
    assert response.status_code == 201


def login(client, email: str):
    return client.post("/api/v1/auth/login", data={"username": email, "password": "factoryai-test-password"})


def test_cookie_login_and_logout(client) -> None:
    email = "cookie-user@factoryai.example"
    register(client, email)
    response = login(client, email)
    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert "factoryai_token=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Path=/" in cookie
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_bearer_compatibility_and_cors(client) -> None:
    email = "bearer-user@factoryai.example"
    register(client, email)
    response = login(client, email)
    token = response.json()["access_token"]
    client.cookies.clear()
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    preflight = client.options("/api/v1/auth/login", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert preflight.headers["access-control-allow-credentials"] == "true"


def test_document_ownership(client, monkeypatch) -> None:
    async def no_processing(_document_id):
        _ = _document_id
        return None

    monkeypatch.setattr("app.api.documents.process_document", no_processing)
    owner = "owner@factoryai.example"
    other = "other@factoryai.example"
    register(client, owner)
    owner_login = login(client, owner)
    owner_cookie = client.cookies.get("factoryai_token")
    document = client.post("/api/v1/documents", files={"file": ("manual.pdf", b"%PDF-1.4\n", "application/pdf")}, data={"document_type": "maintenance_manual"})
    assert document.status_code == 201
    document_id = document.json()["id"]
    client.cookies.clear()
    register(client, other)
    login(client, other)
    assert all(item["id"] != document_id for item in client.get("/api/v1/documents").json())
    assert client.get(f"/api/v1/documents/{document_id}").status_code == 404
    assert client.delete(f"/api/v1/documents/{document_id}").status_code == 404
    assert owner_login.status_code == 200
    assert owner_cookie


def test_rag_cannot_retrieve_another_users_document(client, db_engine, monkeypatch) -> None:
    async def embeddings(_texts):
        _ = _texts
        return [[1.0] + [0.0] * 1535]

    monkeypatch.setattr("app.ai.rag.embed_texts", embeddings)
    register(client, "rag-owner@factoryai.example")
    login(client, "rag-owner@factoryai.example")

    async def create_private_document():
        factory = async_sessionmaker(db_engine, expire_on_commit=False)
        async with factory() as session:
            owner = await session.scalar(select(User).where(User.email == "rag-owner@factoryai.example"))
            document = Document(filename="private-owner-manual.pdf", document_type="maintenance_manual", uploaded_by=owner.id, processing_status=DocumentStatus.READY, chunk_count=1, file_path="uploads/private-owner-manual.pdf", file_size=10)
            session.add(document)
            await session.flush()
            session.add(DocumentChunk(document_id=document.id, page=9, chunk_index=0, text="PRIVATE BEARING PROCEDURE", embedding=[1.0] + [0.0] * 1535))
            await session.commit()
            return document.id

    document_id = asyncio.run(create_private_document())
    client.cookies.clear()
    register(client, "rag-other@factoryai.example")
    login(client, "rag-other@factoryai.example")

    response = client.post("/api/v1/ai/ask", json={"question": "bearing replacement", "document_id": str(document_id)})
    assert response.status_code == 200
    assert response.json()["used_context"] is False
    assert response.json()["sources"] == []
    assert "PRIVATE BEARING PROCEDURE" not in response.json()["answer"]


def test_rag_requires_authentication(client) -> None:
    client.cookies.clear()
    assert client.post("/api/v1/ai/ask", json={"question": "bearing replacement"}).status_code == 401


def test_rag_embedding_failure_is_controlled(client, monkeypatch) -> None:
    register(client, "rag-error@factoryai.example")
    login(client, "rag-error@factoryai.example")

    async def fail(_texts):
        _ = _texts
        raise TimeoutError("provider timeout")

    monkeypatch.setattr("app.ai.rag.embed_texts", fail)
    response = client.post("/api/v1/ai/ask", json={"question": "bearing replacement"})
    assert response.status_code == 503
    assert "provider timeout" not in response.text
    assert "Authorization" not in response.text


def test_rag_llm_failure_is_controlled(client, monkeypatch) -> None:
    register(client, "rag-llm-error@factoryai.example")
    login(client, "rag-llm-error@factoryai.example")
    document_id = uuid4()
    chunk_id = uuid4()

    async def embeddings(_texts):
        _ = _texts
        return [[1.0] + [0.0] * 1535]

    async def chunks(*_args, **_kwargs):
        _ = (_args, _kwargs)
        return [{"id": str(chunk_id), "document_id": str(document_id), "filename": "manual.pdf", "page": 2, "chunk_index": 0, "score": 0.9, "text": "Reference context"}]

    async def fail(_prompt):
        _ = _prompt
        raise TimeoutError("provider timeout")

    monkeypatch.setattr("app.ai.rag.embed_texts", embeddings)
    monkeypatch.setattr("app.ai.rag.similarity_search", chunks)
    monkeypatch.setattr("app.api.assistant.complete", fail)
    response = client.post("/api/v1/ai/ask", json={"question": "bearing replacement"})
    assert response.status_code == 503
    assert "provider timeout" not in response.text


@pytest.mark.parametrize("method,path", [
    ("get", "/api/v1/machines"),
    ("get", "/api/v1/failures"),
    ("get", "/api/v1/maintenance"),
    ("get", "/api/v1/technicians"),
    ("get", "/api/v1/documents"),
    ("get", "/api/v1/analytics/dashboard"),
    ("get", "/api/v1/ai/conversations"),
])
def test_business_routes_require_authentication(client, method, path) -> None:
    client.cookies.clear()
    assert getattr(client, method)(path).status_code == 401


def test_expired_and_forged_tokens_are_rejected(client) -> None:
    client.cookies.clear()
    settings = get_settings()
    expired = jwt.encode({"sub": str(uuid4()), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, settings.jwt_secret, algorithm="HS256")
    forged = jwt.encode({"sub": str(uuid4()), "exp": datetime.now(timezone.utc) + timedelta(minutes=60)}, "wrong-secret", algorithm="HS256")
    assert client.get("/api/v1/auth/me", cookies={"factoryai_token": expired}).status_code == 401
    assert client.get("/api/v1/auth/me", cookies={"factoryai_token": forged}).status_code == 401


def test_password_over_bcrypt_byte_limit_is_validation_error(client) -> None:
    response = client.post("/api/v1/auth/register", json={
        "email": "long-password@factoryai.example",
        "full_name": "Long Password",
        "password": "a" * 73,
    })
    assert response.status_code == 422
    assert "72 UTF-8 bytes" in response.text


def test_registration_ignores_server_managed_fields(client) -> None:
    response = client.post("/api/v1/auth/register", json={
        "email": "overpost@factoryai.example",
        "full_name": "Overpost User",
        "password": "factoryai-test-password",
        "role": "admin",
        "hashed_password": "attacker-value",
        "created_at": "2030-01-01T00:00:00Z",
    })
    assert response.status_code == 201
    assert response.json()["role"] == "user"
    assert "hashed_password" not in response.json()


def test_upload_rejects_oversize_and_sanitizes_filename(client, monkeypatch, tmp_path) -> None:
    register(client, "upload-security@factoryai.example")
    login(client, "upload-security@factoryai.example")
    monkeypatch.setattr("app.api.documents.UPLOAD_ROOT", tmp_path)

    oversized = client.post(
        "/api/v1/documents",
        files={"file": ("large.pdf", b"%PDF-" + b"x" * (25 * 1024 * 1024), "application/pdf")},
        data={"document_type": "maintenance_manual"},
    )
    assert oversized.status_code == 413

    async def no_processing(_document_id):
        _ = _document_id

    monkeypatch.setattr("app.api.documents.process_document", no_processing)
    safe = client.post(
        "/api/v1/documents",
        files={"file": ("../../outside.pdf", b"%PDF-1.4\n", "application/pdf")},
        data={"document_type": "maintenance_manual"},
    )
    assert safe.status_code == 201
    stored_path = safe.json()["id"]
    assert safe.json()["filename"] == "outside.pdf"
    assert not (tmp_path / "outside.pdf").exists()
    assert (tmp_path / stored_path / "outside.pdf").exists()
    assert stored_path
