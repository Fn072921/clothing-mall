import asyncio
import logging
import time
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import StreamingResponse

from app.assistant import AgentRunner
from app.conversations import (
    begin_exchange,
    begin_new_conversation,
    checkpoint_draft,
    delete_conversation,
    display_status,
    finalize_draft,
    get_owned_conversation,
    list_conversations,
    list_display_messages,
    list_sources_by_message,
    load_context,
    record_run_metric,
)
from app.events import sse_event
from app.java_api import JavaUnauthorized
from app.schemas import (
    ChatRequest,
    ConversationMessagesOut,
    ConversationOut,
    MessageOut,
    SourceOut,
)
from app.security import CurrentUser, get_current_user
from app.tools import ToolContext

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1")

_SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "X-Accel-Buffering": "no",
}
_CHECKPOINT_CHARS = 120
_CHECKPOINT_SECONDS = 0.5


@router.get("/conversations", response_model=list[ConversationOut])
async def get_conversations(
    request: Request, user: CurrentUser = Depends(get_current_user)
) -> list[ConversationOut]:
    async with request.app.state.db.session_factory() as session:
        rows = await list_conversations(session, user.id)
        return [ConversationOut.model_validate(row) for row in rows]


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ConversationMessagesOut,
)
async def get_conversation_messages(
    conversation_id: int,
    request: Request,
    user: CurrentUser = Depends(get_current_user),
) -> ConversationMessagesOut:
    async with request.app.state.db.session_factory() as session:
        conversation = await get_owned_conversation(session, user.id, conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="会话不存在")
        messages = await list_display_messages(session, conversation_id)
        sources = await list_sources_by_message(
            session, [message.id for message in messages]
        )
        return ConversationMessagesOut(
            conversation=ConversationOut.model_validate(conversation),
            messages=[
                MessageOut(
                    id=message.id,
                    role=message.role,
                    content=message.content,
                    cards=message.cards or [],
                    sources=[
                        SourceOut(
                            id=source.chunk_id,
                            document_id=source.document_id,
                            title=source.title,
                            section=source.section,
                            version=source.version,
                            excerpt=source.excerpt,
                        )
                        for source in sources.get(message.id, [])
                    ],
                    status=display_status(message),
                    created_at=message.created_at,
                )
                for message in messages
            ],
        )


@router.delete("/conversations/{conversation_id}", status_code=204)
async def remove_conversation(
    conversation_id: int,
    request: Request,
    user: CurrentUser = Depends(get_current_user),
) -> Response:
    runs = request.app.state.active_runs
    if runs.is_active(conversation_id):
        raise HTTPException(status_code=409, detail="会话正在生成回答，暂时不能删除")
    async with request.app.state.db.session_factory() as session:
        conversation = await get_owned_conversation(session, user.id, conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="会话不存在")
        await delete_conversation(session, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/chat")
async def chat(
    payload: ChatRequest,
    request: Request,
    user: CurrentUser = Depends(get_current_user),
) -> StreamingResponse:
    state = request.app.state
    settings = state.settings

    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="消息不能为空")
    if len(message) > settings.max_message_chars:
        raise HTTPException(
            status_code=422,
            detail=f"消息不能超过 {settings.max_message_chars} 字",
        )
    if not getattr(state.llm, "is_configured", True):
        raise HTTPException(status_code=503, detail="模型服务未配置，请联系管理员")
    if not state.limiter.allow(user.id):
        raise HTTPException(status_code=429, detail="请求太频繁，请稍后再试")

    db = state.db
    runs = state.active_runs

    if payload.conversation_id is not None:
        conversation_id = payload.conversation_id
        async with db.session_factory() as session:
            owned = await get_owned_conversation(session, user.id, conversation_id)
            if owned is None:
                raise HTTPException(status_code=404, detail="会话不存在")
        if not runs.acquire(conversation_id):
            raise HTTPException(status_code=409, detail="该会话正在生成回答，请稍候")
        try:
            async with db.session_factory() as session:
                draft_id = await begin_exchange(session, conversation_id, message)
                context = await load_context(
                    session, conversation_id, settings.context_messages
                )
        except LookupError:
            runs.release(conversation_id)
            raise HTTPException(status_code=404, detail="会话不存在") from None
        except Exception:
            runs.release(conversation_id)
            raise
    else:
        async with db.session_factory() as session:
            conversation_id, draft_id = await begin_new_conversation(
                session, user.id, message
            )
            context = await load_context(
                session, conversation_id, settings.context_messages
            )
        runs.acquire(conversation_id)

    runner = AgentRunner(
        llm=state.llm,
        registry=state.registry,
        ctx=ToolContext(
            token=user.token,
            java=state.java,
            guides=state.guide_retriever,
        ),
        max_tool_rounds=settings.max_tool_rounds,
        tool_timeout_seconds=settings.tool_timeout_seconds,
        system_prompt=state.system_prompt,
    )

    async def finalize(
        content: str,
        cards: list[dict[str, Any]],
        sources: list[dict[str, str]],
        status: str,
    ) -> bool:
        return await finalize_draft(
            db.session_factory,
            draft_id,
            content=content,
            cards=cards,
            tool_calls=runner.tool_calls,
            sources=sources,
            status=status,
        )

    async def persist_metrics(status: str) -> None:
        try:
            await record_run_metric(
                db.session_factory,
                conversation_id=conversation_id,
                message_id=draft_id,
                user_id=user.id,
                status=status,
                model=settings.llm_model,
                metrics=runner.metrics(),
            )
        except Exception:
            logger.exception("failed to persist run metric for draft %s", draft_id)

    async def safe_finalize(status: str) -> None:
        try:
            await finalize(runner.text, [], [], status)
        except Exception:
            logger.exception("failed to persist assistant draft %s", draft_id)
        await persist_metrics(status)

    async def event_stream() -> AsyncIterator[str]:
        checkpointed = 0
        last_checkpoint = time.monotonic()
        succeeded = False
        try:
            yield sse_event(
                "meta", {"conversation_id": conversation_id, "message_id": draft_id}
            )
            yield sse_event("status", {"text": "正在思考"})
            async for event in runner.stream(context):
                kind = event["type"]
                if kind == "delta":
                    yield sse_event("delta", {"text": event["text"]})
                    if (
                        len(runner.text) - checkpointed >= _CHECKPOINT_CHARS
                        or time.monotonic() - last_checkpoint >= _CHECKPOINT_SECONDS
                    ):
                        await checkpoint_draft(db.session_factory, draft_id, runner.text)
                        checkpointed = len(runner.text)
                        last_checkpoint = time.monotonic()
                elif kind == "status":
                    if len(runner.text) > checkpointed:
                        await checkpoint_draft(db.session_factory, draft_id, runner.text)
                        checkpointed = len(runner.text)
                        last_checkpoint = time.monotonic()
                    yield sse_event("status", {"text": event["text"]})
                elif kind == "error":
                    yield sse_event(
                        "error", {"code": event["code"], "message": event["message"]}
                    )

            if runner.error is None:
                saved = await finalize(
                    runner.text, runner.cards, runner.sources, "complete"
                )
                await persist_metrics("complete")
                succeeded = True
                if runner.cards:
                    yield sse_event("cards", {"cards": runner.cards})
                if saved and runner.sources:
                    yield sse_event("sources", {"sources": runner.sources})
                yield sse_event(
                    "done",
                    {
                        "message_id": draft_id,
                        "conversation_id": conversation_id,
                        "status": "complete",
                    },
                )
            else:
                await safe_finalize("interrupted")
        except JavaUnauthorized:
            await safe_finalize("interrupted")
            yield sse_event(
                "error",
                {"code": "unauthorized", "message": "登录已过期，请重新登录"},
            )
        except asyncio.CancelledError:
            # The draft row already holds the last checkpoint; on reload its
            # "streaming" status is shown as interrupted.
            raise
        except Exception:
            logger.exception("chat stream failed")
            await safe_finalize("interrupted")
            if not succeeded:
                yield sse_event(
                    "error",
                    {"code": "internal", "message": "助手暂时不可用，请稍后再试"},
                )
        finally:
            runs.release(conversation_id)

    return StreamingResponse(
        event_stream(), media_type="text/event-stream", headers=_SSE_HEADERS
    )
