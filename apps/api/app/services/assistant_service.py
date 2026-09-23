from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from time import perf_counter
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import embed_texts
from app.ai.graphs.router_graph import build_router_graph
from app.ai.llm import complete
from app.ai.providers import provider_name
from app.ai.retriever import similarity_search
from app.core.config import get_settings
from app.db.base import AIConversation, AIMessage
from app.repositories import assistant_repository


async def run_assistant_graph(session: AsyncSession, user_id: UUID, question: str, history: list[dict]) -> dict:
    settings = get_settings()

    async def retrieve(query: str) -> list[dict]:
        vector = (await embed_texts([query]))[0]
        return await similarity_search(session, vector, top_k=settings.rag_top_k, owner_id=user_id, relevance_threshold=settings.rag_relevance_threshold)

    graph = build_router_graph(retrieve=retrieve, complete=complete, session=session)
    return await graph.ainvoke({"question": question, "history": history})


async def create_conversation(session: AsyncSession, user_id: UUID, title: str | None) -> AIConversation:
    return await assistant_repository.create_conversation(session, user_id, title or "New maintenance conversation")


async def get_owned(session: AsyncSession, conversation_id: UUID, user_id: UUID) -> AIConversation | None:
    return await assistant_repository.get_owned_conversation(session, conversation_id, user_id)


async def list_owned(session: AsyncSession, user_id: UUID, limit: int) -> list[AIConversation]:
    return await assistant_repository.list_conversations(session, user_id, limit)


async def get_detail(session: AsyncSession, conversation: AIConversation, message_limit: int) -> tuple[AIConversation, list[AIMessage]]:
    return conversation, await assistant_repository.list_messages(session, conversation.id, message_limit)


async def delete_owned(session: AsyncSession, conversation: AIConversation) -> None:
    await assistant_repository.delete_conversation(session, conversation)


async def post_message(
    session: AsyncSession,
    conversation: AIConversation,
    user_id: UUID,
    content: str,
    runner: Callable[[AsyncSession, UUID, str, list[dict]], Awaitable[dict]] | None = None,
) -> tuple[AIMessage, dict]:
    question = content.strip()
    if not question:
        raise ValueError("Message content cannot be empty")
    settings = get_settings()
    previous = await assistant_repository.list_messages(session, conversation.id, settings.assistant_history_messages)
    history = [{"role": message.role, "content": message.content} for message in previous]
    user_message = AIMessage(conversation_id=conversation.id, role="user", content=question, tools_used=[], sources=[])
    session.add(user_message)
    await session.commit()
    if conversation.title == "New maintenance conversation":
        conversation.title = question[:50]
    started = perf_counter()
    try:
        result = await (runner or run_assistant_graph)(session, user_id, question, history)
        answer = result.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise RuntimeError("Router returned an invalid assistant answer")
    except Exception:
        await session.refresh(conversation)
        conversation.updated_at = datetime.now(timezone.utc)
        await session.commit()
        raise
    metadata = {"route": result.get("route", "FALLBACK"), "tools_used": result.get("tools_used", []), "sources": result.get("sources", []), "model": provider_name() if settings.ai_provider == "demo" else settings.llm_model, "provider": settings.ai_provider, "latency_ms": round((perf_counter() - started) * 1000)}
    assistant_message = AIMessage(conversation_id=conversation.id, role="assistant", content=answer, route=metadata["route"], tools_used=metadata["tools_used"], sources=metadata["sources"], model=metadata["model"], latency_ms=metadata["latency_ms"])
    session.add(assistant_message)
    conversation.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(assistant_message)
    return assistant_message, metadata
