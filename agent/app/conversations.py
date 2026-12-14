from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import Conversation, Message, RunMetric, utcnow

_TITLE_LIMIT = 30


def make_title(text: str) -> str:
    compact = " ".join(text.split())
    if len(compact) > _TITLE_LIMIT:
        return compact[:_TITLE_LIMIT] + "…"
    return compact or "新对话"


async def list_conversations(
    session: AsyncSession, user_id: int, limit: int = 50
) -> list[Conversation]:
    result = await session.scalars(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(limit)
    )
    return list(result)


async def get_owned_conversation(
    session: AsyncSession, user_id: int, conversation_id: int
) -> Conversation | None:
    return await session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
    )


async def begin_new_conversation(
    session: AsyncSession, user_id: int, content: str
) -> tuple[int, int]:
    conversation = Conversation(user_id=user_id, title=make_title(content))
    session.add(conversation)
    await session.flush()
    session.add(
        Message(
            conversation_id=conversation.id,
            role="user",
            content=content,
            status="complete",
        )
    )
    draft = Message(
        conversation_id=conversation.id,
        role="assistant",
        content="",
        status="streaming",
    )
    session.add(draft)
    await session.commit()
    await session.refresh(draft)
    return conversation.id, draft.id


async def begin_exchange(
    session: AsyncSession, conversation_id: int, content: str
) -> int:
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None:
        raise LookupError("conversation not found")
    session.add(
        Message(
            conversation_id=conversation_id,
            role="user",
            content=content,
            status="complete",
        )
    )
    draft = Message(
        conversation_id=conversation_id,
        role="assistant",
        content="",
        status="streaming",
    )
    session.add(draft)
    conversation.updated_at = utcnow()
    await session.commit()
    await session.refresh(draft)
    return draft.id


async def load_context(
    session: AsyncSession, conversation_id: int, limit: int
) -> list[dict[str, str]]:
    result = await session.scalars(
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.role.in_(("user", "assistant")),
        )
        .order_by(Message.id.desc())
        .limit(limit * 2)
    )
    rows = list(result)
    usable = [
        message
        for message in reversed(rows)
        if message.role == "user" or message.content.strip()
    ]
    return [
        {"role": message.role, "content": message.content}
        for message in usable[-limit:]
    ]


async def list_display_messages(
    session: AsyncSession, conversation_id: int
) -> list[Message]:
    result = await session.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.asc())
    )
    return [
        message
        for message in result
        if message.role == "user"
        or message.content.strip()
        or bool(message.cards)
    ]


def display_status(message: Message) -> str:
    return "interrupted" if message.status == "streaming" else message.status


async def checkpoint_draft(
    session_factory: async_sessionmaker[AsyncSession],
    message_id: int,
    content: str,
) -> None:
    async with session_factory() as session:
        await session.execute(
            update(Message)
            .where(Message.id == message_id, Message.status == "streaming")
            .values(content=content)
        )
        await session.commit()


async def finalize_draft(
    session_factory: async_sessionmaker[AsyncSession],
    message_id: int,
    *,
    content: str,
    cards: list[dict[str, Any]],
    tool_calls: list[dict[str, Any]],
    status: str,
) -> None:
    async with session_factory() as session:
        message = await session.get(Message, message_id)
        if message is None or message.status != "streaming":
            return
        if not content.strip() and not cards:
            await session.delete(message)
            await session.commit()
            return
        message.content = content
        message.cards = cards or None
        message.tool_calls = tool_calls or None
        message.status = status
        conversation = await session.get(Conversation, message.conversation_id)
        if conversation is not None:
            conversation.updated_at = utcnow()
        await session.commit()


async def record_run_metric(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    conversation_id: int,
    message_id: int,
    user_id: int,
    status: str,
    model: str,
    metrics: dict[str, int],
) -> None:
    async with session_factory() as session:
        session.add(
            RunMetric(
                conversation_id=conversation_id,
                message_id=message_id,
                user_id=user_id,
                status=status,
                model=model,
                **metrics,
            )
        )
        await session.commit()


async def delete_conversation(session: AsyncSession, conversation_id: int) -> None:
    await session.execute(
        delete(Message).where(Message.conversation_id == conversation_id)
    )
    await session.execute(
        delete(Conversation).where(Conversation.id == conversation_id)
    )
    await session.commit()
