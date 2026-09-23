from datetime import datetime
from uuid import UUID

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=4000)


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: Literal["user", "assistant"]
    content: str
    route: Literal["RAG", "DATABASE", "HYBRID", "FALLBACK"] | None
    tools_used: list
    sources: list
    latency_ms: int | None
    model: str | None
    created_at: datetime


class AssistantResponse(BaseModel):
    answer: str
    route: Literal["RAG", "DATABASE", "HYBRID", "FALLBACK"]
    tools_used: list[str]
    sources: list
    message_id: UUID
    provider: Literal["external", "demo"] = "external"


class ConversationDetail(ConversationRead):
    messages: list[MessageRead]
