import asyncio
import json

from app.assistant import AgentRunner, CardCollector
from app.java_api import JavaUnauthorized
from app.llm import LLMError
from app.rag.models import KnowledgeSource
from app.tools import ToolContext, build_registry
from tests.fakes import FakeGuides, FakeJava, FakeLLM


def runner(llm, java, *, max_rounds=5, timeout=1.0, guides=None):
    return AgentRunner(
        llm=llm,
        registry=build_registry(guides),
        ctx=ToolContext(token="tok", java=java, guides=guides),
        max_tool_rounds=max_rounds,
        tool_timeout_seconds=timeout,
    )


async def consume(agent):
    return [event async for event in agent.stream([{"role": "user", "content": "q"}])]


def test_card_collector_dedupes_and_caps_by_type():
    collector = CardCollector()
    collector.add([{"type": "product", "id": 1}, {"type": "product", "id": 1}])
    collector.add([{"type": "product", "id": i} for i in range(2, 7)])
    collector.add([{"type": "order", "order_no": f"o{i}"} for i in range(1, 5)])
    collector.add([{"type": "unknown", "id": 9}])

    cards = collector.result()

    assert [c["id"] for c in cards if c["type"] == "product"] == [1, 2, 3, 4]
    assert [c["order_no"] for c in cards if c["type"] == "order"] == ["o1", "o2"]


async def test_malformed_tool_arguments_go_back_to_model_without_calling_java():
    llm = FakeLLM(
        [
            {
                "tool_calls": [
                    {"id": "c1", "name": "search_products", "arguments": "not json"}
                ]
            },
            {"text": ["我重新整理一下条件。"]},
        ]
    )
    java = FakeJava()
    agent = runner(llm, java)

    events = await consume(agent)

    assert [e["type"] for e in events] == ["status", "delta"]
    assert events[-1]["text"] == "我重新整理一下条件。"
    assert java.calls == []
    assert agent.tool_calls[0]["status"] == "error"
    tool_message = llm.seen_messages[1][-1]
    assert tool_message["role"] == "tool"
    assert "参数" in json.loads(tool_message["content"])["error"]


async def test_tool_exception_is_fed_back_to_model():
    class ExplodingJava(FakeJava):
        async def get(self, token, path, params=None):
            raise RuntimeError("boom with internal details")

    llm = FakeLLM(
        [
            {"tool_calls": [{"id": "c1", "name": "list_categories", "arguments": "{}"}]},
            {"text": ["暂时查不到分类。"]},
        ]
    )
    agent = runner(llm, ExplodingJava())

    events = await consume(agent)

    assert events[-1] == {"type": "delta", "text": "暂时查不到分类。"}
    content = json.loads(llm.seen_messages[1][-1]["content"])
    assert "internal details" not in content["error"]
    assert agent.error is None


async def test_slow_tool_times_out_as_recoverable_error():
    class SlowJava(FakeJava):
        async def get(self, token, path, params=None):
            await asyncio.sleep(0.05)
            return {"categories": []}

    llm = FakeLLM(
        [
            {
                "tool_calls": [
                    {"id": "c1", "name": "list_categories", "arguments": "{}"}
                ]
            },
            {"text": ["查询超时了。"]},
        ]
    )
    agent = runner(llm, SlowJava(), timeout=0.001)

    await consume(agent)

    assert agent.tool_calls[0]["status"] == "error"
    assert "超时" in agent.tool_calls[0]["error"]


async def test_unauthorized_is_not_swallowed_as_tool_error():
    llm = FakeLLM(
        [
            {
                "tool_calls": [
                    {"id": "c1", "name": "list_categories", "arguments": "{}"}
                ]
            }
        ]
    )
    java = FakeJava(errors={"/api/categories/tree": JavaUnauthorized()})
    agent = runner(llm, java)

    try:
        await consume(agent)
    except JavaUnauthorized:
        pass
    else:
        raise AssertionError("JavaUnauthorized should propagate")

    assert agent.tool_calls == []


async def test_llm_failure_sets_error_and_keeps_streamed_text():
    llm = FakeLLM([{"text": ["已经说了一半"], "error": LLMError("模型服务暂时不可用，请稍后再试")}])
    agent = runner(llm, FakeJava())

    events = await consume(agent)

    assert [e["type"] for e in events] == ["delta", "error"]
    assert agent.text == "已经说了一半"
    assert agent.error == {
        "code": "llm_unavailable",
        "message": "模型服务暂时不可用，请稍后再试",
    }


async def test_guidance_tool_supplies_excerpts_and_dedupes_sources():
    source = KnowledgeSource(
        id="chunk-1",
        document_id="care",
        title="新衣服怎么洗和保养",
        section="洗标优先于任何护理经验",
        version="1",
        excerpt="先看衣服内侧的洗标。",
    )
    guides = FakeGuides([source])
    llm = FakeLLM(
        [
            {
                "tool_calls": [
                    {
                        "id": "g1",
                        "name": "search_guides",
                        "arguments": '{"query":"棉质衣服怎么洗"}',
                    }
                ]
            },
            {
                "tool_calls": [
                    {
                        "id": "g2",
                        "name": "search_guides",
                        "arguments": '{"query":"洗标在哪里"}',
                    }
                ]
            },
            {"text": ["可以先看衣服内侧的洗标。"]},
        ]
    )
    agent = runner(llm, FakeJava(), guides=guides)

    events = await consume(agent)

    assert [event["text"] for event in events if event["type"] == "status"] == [
        "正在查阅购物指南",
        "正在查阅购物指南",
    ]
    assert agent.sources == [source.as_dict()]
    assert agent.tool_calls[0]["name"] == "search_guides"
    assert agent.tool_calls[0]["status"] == "ok"
    tool_content = json.loads(llm.seen_messages[1][-1]["content"])
    assert tool_content["guides"][0]["excerpt"] == source.excerpt
    assert "chunk-1" not in llm.seen_messages[1][-1]["content"]
    assert agent.cards == []


async def test_tool_round_limit_stops_execution_and_explains():
    def always_search():
        return [{"id": "c1", "name": "list_categories", "arguments": "{}"}]

    llm = FakeLLM(
        [
            {"tool_calls": always_search},
            {"tool_calls": always_search},
            {"tool_calls": always_search},
        ]
    )
    java = FakeJava({"/api/categories/tree": []})
    agent = runner(llm, java, max_rounds=2)

    events = await consume(agent)

    assert len(llm.seen_messages) == 3
    assert len(java.calls) == 2
    assert events[-1]["type"] == "delta"
    assert "查询步骤太多" in events[-1]["text"]
    assert agent.error is None
