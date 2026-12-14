from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Protocol

from openai import AsyncOpenAI

from app.config import Settings


class LLMError(Exception):
    """A user-safe model failure. Internal provider details stay in the cause."""


@dataclass(frozen=True)
class LLMTextDelta:
    text: str


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str = "{}"


@dataclass(frozen=True)
class LLMUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@dataclass(frozen=True)
class LLMTurnEnd:
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: LLMUsage | None = None


class LLMClient(Protocol):
    @property
    def is_configured(self) -> bool: ...

    def stream_turn(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> AsyncIterator[LLMTextDelta | LLMTurnEnd]: ...


class OpenAICompatibleLLM:
    def __init__(self, settings: Settings, client: AsyncOpenAI | None = None) -> None:
        self._settings = settings
        self._client = client or AsyncOpenAI(
            api_key=settings.llm_api_key or "not-configured",
            base_url=settings.llm_base_url,
            timeout=settings.llm_timeout_seconds,
            max_retries=0,
        )

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.llm_api_key.strip())

    async def stream_turn(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> AsyncIterator[LLMTextDelta | LLMTurnEnd]:
        if not self.is_configured:
            raise LLMError("模型服务未配置，请联系管理员")

        pending: dict[int, dict[str, str]] = {}
        usage: LLMUsage | None = None
        try:
            kwargs: dict[str, Any] = {
                "model": self._settings.llm_model,
                "messages": messages,
                "stream": True,
                "temperature": 0.3,
                "stream_options": {"include_usage": True},
            }
            if tools:
                kwargs["tools"] = tools
            stream = await self._client.chat.completions.create(**kwargs)
            async for chunk in stream:
                raw_usage = getattr(chunk, "usage", None)
                if raw_usage is not None:
                    usage = LLMUsage(
                        prompt_tokens=_token_count(raw_usage, "prompt_tokens"),
                        completion_tokens=_token_count(raw_usage, "completion_tokens"),
                        total_tokens=_token_count(raw_usage, "total_tokens"),
                    )
                choices = getattr(chunk, "choices", None)
                if not choices:
                    continue
                delta = getattr(choices[0], "delta", None)
                if delta is None:
                    continue

                content = getattr(delta, "content", None)
                if isinstance(content, str) and content:
                    yield LLMTextDelta(content)

                for index, part in enumerate(getattr(delta, "tool_calls", None) or []):
                    key = getattr(part, "index", None)
                    slot = pending.setdefault(
                        key if isinstance(key, int) else index,
                        {"id": "", "name": "", "arguments": ""},
                    )
                    call_id = getattr(part, "id", None)
                    if isinstance(call_id, str) and call_id:
                        slot["id"] = call_id
                    function = getattr(part, "function", None)
                    if function is not None:
                        name = getattr(function, "name", None)
                        if isinstance(name, str) and name:
                            slot["name"] += name
                        arguments = getattr(function, "arguments", None)
                        if isinstance(arguments, str) and arguments:
                            slot["arguments"] += arguments
        except LLMError:
            raise
        except Exception as exc:
            raise LLMError("模型服务暂时不可用，请稍后再试") from exc

        calls: list[ToolCall] = []
        for index in sorted(pending):
            slot = pending[index]
            if not slot["name"]:
                continue
            calls.append(
                ToolCall(
                    id=slot["id"] or f"call_{index}",
                    name=slot["name"],
                    arguments=slot["arguments"] or "{}",
                )
            )
        yield LLMTurnEnd(tool_calls=calls, usage=usage)


def _token_count(usage: Any, field: str) -> int:
    value = getattr(usage, field, None)
    return int(value) if isinstance(value, (int, float)) else 0
