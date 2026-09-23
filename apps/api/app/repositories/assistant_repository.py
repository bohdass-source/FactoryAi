from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import AIConversation, AIMessage


async def create_conversation(session: AsyncSession, user_id: UUID, title: str) -> AIConversation:
    conversation = AIConversation(user_id=user_id, title=title)
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return conversation


async def list_conversations(session: AsyncSession, user_id: UUID, limit: int) -> list[AIConversation]:
    result = await session.scalars(select(AIConversation).where(AIConversation.user_id == user_id).order_by(AIConversation.updated_at.desc()).limit(limit))
    return list(result.all())


async def get_owned_conversation(session: AsyncSession, conversation_id: UUID, user_id: UUID) -> AIConversation | None:
    return await session.scalar(select(AIConversation).where(AIConversation.id == conversation_id, AIConversation.user_id == user_id))


async def list_messages(session: AsyncSession, conversation_id: UUID, limit: int) -> list[AIMessage]:
    result = await session.scalars(select(AIMessage).where(AIMessage.conversation_id == conversation_id).order_by(AIMessage.created_at.desc()).limit(limit))
    return list(reversed(result.all()))


async def delete_conversation(session: AsyncSession, conversation: AIConversation) -> None:
    await session.execute(delete(AIMessage).where(AIMessage.conversation_id == conversation.id))
    await session.delete(conversation)
    await session.commit()
