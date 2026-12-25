from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: int | None = Field(default=None, gt=0)
    message: str = Field(min_length=1, max_length=8000)


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime


class SourceOut(BaseModel):
    id: str
    document_id: str
    title: str
    section: str
    version: str
    excerpt: str


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    cards: list[dict[str, Any]] = Field(default_factory=list)
    sources: list[SourceOut] = Field(default_factory=list)
    status: str
    created_at: datetime


class ConversationMessagesOut(BaseModel):
    conversation: ConversationOut
    messages: list[MessageOut]
