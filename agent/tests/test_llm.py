from types import SimpleNamespace

import pytest

from app.config import Settings
from app.llm import (
    LLMError,
    LLMTextDelta,
    LLMTurnEnd,
    LLMUsage,
    OpenAICompatibleLLM,
    ToolCall,
)


def _chunk(content=None, tool_calls=None, choices=True):
    if not choices:
        return SimpleNamespace(choices=[])
    delta = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta)])


def _tool(index, call_id=None, name=None, arguments=None):
    return SimpleNamespace(
        index=index,
        id=call_id,
        function=SimpleNamespace(name=name, arguments=arguments),
    )


class _FakeCompletions:
    def __init__(self, stream=None, error=None):
        self.stream = stream
        self.error = error
        self.kwargs = None

    async def create(self, **kwargs):
        self.kwargs = kwargs
        if self.error is not None:
            raise self.error
        return self.stream


def _llm(completions, api_key="key"):
    client = SimpleNamespace(
        chat=SimpleNamespace(completions=completions),
    )
    settings = Settings(llm_api_key=api_key, llm_model="test-model")
    return OpenAICompatibleLLM(settings, client=client)


async def _stream(stream):
    return [chunk async for chunk in stream]


async def test_stream_assembles_text_and_split_tool_call_arguments():
    async def chunks():
        yield _chunk("你好")
        yield _chunk(tool_calls=[_tool(0, call_id="call_a", name="search_", arguments='{"max')])
        yield _chunk(choices=False)
        yield _chunk("，稍等")
        yield _chunk(tool_calls=[_tool(0, name="products", arguments='_price":200}')])
        yield _chunk(tool_calls=[_tool(1, call_id="call_b", name="list_categories", arguments="")])

    completions = _FakeCompletions(stream=chunks())
    llm = _llm(completions)
    tools = [{"type": "function", "function": {"name": "search_products"}}]

    events = await _stream(llm.stream_turn([{"role": "user", "content": "hi"}], tools))

    assert [e.text for e in events if isinstance(e, LLMTextDelta)] == ["你好", "，稍等"]
    end = events[-1]
    assert isinstance(end, LLMTurnEnd)
    assert end.tool_calls == [
        ToolCall(id="call_a", name="search_products", arguments='{"max_price":200}'),
        ToolCall(id="call_b", name="list_categories", arguments="{}"),
    ]
    assert completions.kwargs["model"] == "test-model"
    assert completions.kwargs["stream"] is True
    assert completions.kwargs["tools"] == tools


async def test_empty_tools_are_not_sent_to_provider():
    async def chunks():
        yield _chunk("好的")
        yield _chunk()

    completions = _FakeCompletions(stream=chunks())
    llm = _llm(completions)

    await _stream(llm.stream_turn([{"role": "user", "content": "hi"}], []))

    assert "tools" not in completions.kwargs


async def test_usage_arrives_on_the_choiceless_final_chunk():
    async def chunks():
        yield _chunk("好的")
        yield SimpleNamespace(
            choices=[],
            usage=SimpleNamespace(
                prompt_tokens=120, completion_tokens=18, total_tokens=138
            ),
        )

    completions = _FakeCompletions(stream=chunks())
    llm = _llm(completions)

    events = await _stream(llm.stream_turn([{"role": "user", "content": "hi"}], []))

    assert events[-1].usage == LLMUsage(120, 18, 138)
    assert completions.kwargs["stream_options"] == {"include_usage": True}


async def test_provider_without_usage_leaves_it_unset():
    async def chunks():
        yield _chunk("好的")

    llm = _llm(_FakeCompletions(stream=chunks()))

    events = await _stream(llm.stream_turn([{"role": "user", "content": "hi"}], []))

    assert events[-1].usage is None


async def test_missing_api_key_is_reported_as_not_configured():
    async def chunks():
        if False:
            yield None

    llm = _llm(_FakeCompletions(stream=chunks()), api_key="")

    assert llm.is_configured is False
    with pytest.raises(LLMError, match="未配置"):
        await _stream(llm.stream_turn([], []))


async def test_provider_failure_is_wrapped_without_details():
    llm = _llm(_FakeCompletions(error=RuntimeError("secret upstream detail")))

    with pytest.raises(LLMError) as exc_info:
        await _stream(llm.stream_turn([], []))

    assert "secret upstream detail" not in str(exc_info.value)
    assert "暂时不可用" in str(exc_info.value)
