import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator
from typing import Any

from app.java_api import JavaAPIError, JavaUnauthorized, JavaUnavailable
from app.llm import LLMClient, LLMError, LLMTextDelta, LLMTurnEnd, ToolCall
from app.prompts import build_system_prompt
from app.rag.models import KnowledgeSource
from app.tools import ToolContext, ToolError, ToolRegistry
from app.workflow import build_workflow

logger = logging.getLogger(__name__)

MAX_TOOL_RESULT_CHARS = 6000
MAX_RECORDED_ARGS_CHARS = 500
_TOOL_STATUS = {
    "list_categories": "正在查询商品分类",
    "search_products": "正在查询商品",
    "get_product_detail": "正在查看商品详情",
    "list_my_orders": "正在查询你的订单",
    "get_my_order": "正在查询订单详情",
    "search_guides": "正在查阅购物指南",
}
_LIMIT_MESSAGE = (
    "抱歉，这次需要的查询步骤太多，我暂时没能给出可靠结论。"
    "可以补充更具体的条件再试一次。"
)
_END = object()


class CardCollector:
    LIMITS = {"product": 4, "order": 2}

    def __init__(self) -> None:
        self._cards: list[dict[str, Any]] = []
        self._seen: set[tuple[str, Any]] = set()
        self._counts = {kind: 0 for kind in self.LIMITS}

    def add(self, cards: list[dict[str, Any]]) -> None:
        for card in cards:
            kind = card.get("type")
            if kind not in self.LIMITS:
                continue
            identity = card.get("id") if kind == "product" else card.get("order_no")
            key = (kind, identity)
            if identity is None or key in self._seen:
                continue
            if self._counts[kind] >= self.LIMITS[kind]:
                continue
            self._seen.add(key)
            self._counts[kind] += 1
            self._cards.append(dict(card))

    def result(self) -> list[dict[str, Any]]:
        return list(self._cards)


class AgentRunner:
    """Runs one question through the LangGraph workflow and exposes its result."""

    def __init__(
        self,
        *,
        llm: LLMClient,
        registry: ToolRegistry,
        ctx: ToolContext,
        max_tool_rounds: int,
        tool_timeout_seconds: float,
        system_prompt: str | None = None,
    ) -> None:
        self.llm = llm
        self.registry = registry
        self.ctx = ctx
        self.max_tool_rounds = max_tool_rounds
        self.tool_timeout_seconds = tool_timeout_seconds
        self.system_prompt = system_prompt or build_system_prompt()
        self.text = ""
        self.cards: list[dict[str, Any]] = []
        self.tool_calls: list[dict[str, Any]] = []
        self.error: dict[str, str] | None = None
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.first_token_ms: int | None = None
        self.total_ms = 0
        self.tool_rounds = 0
        self.tool_errors = 0
        self._cards = CardCollector()
        self._sources: list[dict[str, str]] = []
        self._source_ids: set[str] = set()
        self._queue: asyncio.Queue[dict[str, Any] | object] = asyncio.Queue()
        self._stream_started = 0.0
        self._graph = build_workflow(self)

    @property
    def sources(self) -> list[dict[str, str]]:
        return list(self._sources)

    def metrics(self) -> dict[str, int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.prompt_tokens + self.completion_tokens,
            "first_token_ms": self.first_token_ms or 0,
            "total_ms": self.total_ms,
            "tool_rounds": self.tool_rounds,
            "tool_calls": len(self.tool_calls),
            "tool_errors": self.tool_errors,
        }

    async def stream(self, history: list[dict[str, str]]) -> AsyncIterator[dict[str, Any]]:
        started = time.perf_counter()
        self._stream_started = started
        self._queue = asyncio.Queue()
        initial = {
            "history": [dict(message) for message in history],
            "messages": [],
            "pending_calls": [],
            "tool_rounds": 0,
            "outcome": "",
        }
        task = asyncio.create_task(self._run_graph(initial))
        try:
            while True:
                item = await self._queue.get()
                if item is _END:
                    break
                yield item
            await task
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            self.total_ms = _elapsed_ms(started)

    async def _run_graph(self, initial: dict[str, Any]) -> None:
        try:
            await self._graph.ainvoke(
                initial,
                config={"recursion_limit": 3 * self.max_tool_rounds + 10},
            )
        finally:
            self._queue.put_nowait(_END)

    def prepare_node(self, state: dict[str, Any]) -> dict[str, Any]:
        history = state.get("history") or []
        return {
            "messages": [
                {"role": "system", "content": self.system_prompt},
                *history,
            ],
            "pending_calls": [],
            "tool_rounds": 0,
            "outcome": "",
        }

    async def agent_node(self, state: dict[str, Any]) -> dict[str, Any]:
        messages = list(state.get("messages") or [])
        calls: list[ToolCall] = []
        turn_text = ""
        try:
            async for event in self.llm.stream_turn(
                messages, self.registry.specs()
            ):
                if isinstance(event, LLMTextDelta):
                    if self.first_token_ms is None:
                        self.first_token_ms = _elapsed_ms(self._stream_started)
                    turn_text += event.text
                    self.text += event.text
                    self._emit({"type": "delta", "text": event.text})
                elif isinstance(event, LLMTurnEnd):
                    calls = event.tool_calls
                    if event.usage is not None:
                        self.prompt_tokens += event.usage.prompt_tokens
                        self.completion_tokens += event.usage.completion_tokens
        except LLMError as exc:
            self.error = {"code": "llm_unavailable", "message": str(exc)}
            self._emit({"type": "error", **self.error})
            return {"outcome": "error"}

        if not calls:
            return {"outcome": "finish"}

        if self.tool_rounds >= self.max_tool_rounds:
            fallback = ("\n\n" if self.text.strip() else "") + _LIMIT_MESSAGE
            self.text += fallback
            self._emit({"type": "delta", "text": fallback})
            return {"outcome": "finish"}

        messages.append(
            {
                "role": "assistant",
                "content": turn_text or None,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.name,
                            "arguments": call.arguments,
                        },
                    }
                    for call in calls
                ],
            }
        )
        return {
            "messages": messages,
            "pending_calls": calls,
            "outcome": "tools",
        }

    def route_after_agent(self, state: dict[str, Any]) -> str:
        return "tools" if state.get("outcome") == "tools" else "finalize"

    async def tools_node(self, state: dict[str, Any]) -> dict[str, Any]:
        self.tool_rounds += 1
        messages = list(state.get("messages") or [])
        calls: list[ToolCall] = list(state.get("pending_calls") or [])
        for call in calls:
            self._emit(
                {
                    "type": "status",
                    "text": _TOOL_STATUS.get(call.name, "正在查询信息"),
                }
            )
            content, record = await self._run_tool(call)
            self.tool_calls.append(record)
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": content}
            )
        return {
            "messages": messages,
            "pending_calls": [],
            "tool_rounds": self.tool_rounds,
            "outcome": "continue",
        }

    def finalize_node(self, state: dict[str, Any]) -> dict[str, Any]:
        if self.error is not None:
            return {"outcome": "error"}
        self.cards = self._cards.result()
        if not self.text.strip() and not self.cards:
            fallback = "抱歉，我暂时没有找到合适的结果，可以补充条件再试一次。"
            self.text += fallback
            self._sources.clear()
            self._source_ids.clear()
            self._emit({"type": "delta", "text": fallback})
        return {"outcome": "finish"}

    def _emit(self, event: dict[str, Any]) -> None:
        self._queue.put_nowait(event)

    async def _run_tool(self, call: ToolCall) -> tuple[str, dict[str, Any]]:
        started = time.perf_counter()
        parsed_args: dict[str, Any] | None = None
        error_text: str | None = None

        try:
            try:
                raw_args = json.loads(call.arguments) if call.arguments.strip() else {}
            except json.JSONDecodeError:
                raise ToolError("工具参数不是合法的 JSON") from None
            if not isinstance(raw_args, dict):
                raise ToolError("工具参数必须是 JSON 对象")
            parsed_args = raw_args
            try:
                outcome = await asyncio.wait_for(
                    self.registry.execute(call.name, raw_args, self.ctx),
                    timeout=self.tool_timeout_seconds,
                )
            except asyncio.TimeoutError:
                raise ToolError("查询超时，请稍后再试") from None
        except JavaUnauthorized:
            raise
        except ToolError as exc:
            error_text = str(exc)
        except JavaAPIError as exc:
            if isinstance(exc, JavaUnavailable):
                error_text = "商城服务暂时不可用，请稍后再试"
            else:
                error_text = "查询失败，请稍后再试"
        except Exception:
            logger.exception("tool %s failed unexpectedly", call.name)
            error_text = "查询失败，请稍后再试"
        else:
            self._cards.add(outcome.cards)
            self._record_sources(outcome.sources)
            content = json.dumps(outcome.data, ensure_ascii=False, separators=(",", ":"))
            if len(content) > MAX_TOOL_RESULT_CHARS:
                content = content[:MAX_TOOL_RESULT_CHARS] + "…"
            record = {
                "name": call.name,
                "arguments": _clip(json.dumps(parsed_args, ensure_ascii=False)),
                "status": "ok",
                "duration_ms": _elapsed_ms(started),
            }
            return content, record

        self.tool_errors += 1
        record = {
            "name": call.name,
            "arguments": _clip(
                json.dumps(parsed_args, ensure_ascii=False)
                if parsed_args is not None
                else call.arguments
            ),
            "status": "error",
            "duration_ms": _elapsed_ms(started),
            "error": error_text,
        }
        return json.dumps({"error": error_text}, ensure_ascii=False), record

    def _record_sources(self, sources: list[KnowledgeSource]) -> None:
        for source in sources:
            if source.id in self._source_ids:
                continue
            self._source_ids.add(source.id)
            self._sources.append(source.as_dict())


def _clip(text: str) -> str:
    if len(text) > MAX_RECORDED_ARGS_CHARS:
        return text[: MAX_RECORDED_ARGS_CHARS - 1] + "…"
    return text


def _elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)
