import json

from sqlalchemy import select

from app.db import Message, MessageSource
from app.java_api import JavaAPIError, JavaUnauthorized, JavaUser
from app.llm import LLMError
from app.rag.models import KnowledgeSource
from tests.conftest import auth, make_client
from tests.fakes import FakeGuides, FakeJava, FakeLLM
from tests.sse_utils import parse_sse

PRODUCT_LIST = {
    "list": [
        {
            "id": 1,
            "name": "纯棉圆领T恤",
            "subtitle": "100% 精梳棉",
            "categoryName": "女装",
            "mainImage": "/images/seed/p1.svg",
            "minPrice": 59,
            "maxPrice": 69,
            "colors": ["白色", "黑色"],
            "totalStock": 12,
            "sales": 5,
        },
        {
            "id": 4,
            "name": "法式碎花连衣裙",
            "subtitle": "收腰显瘦",
            "categoryName": "女装",
            "mainImage": "/images/seed/p4.svg",
            "minPrice": 199,
            "maxPrice": 199,
            "colors": ["碎花"],
            "totalStock": 3,
            "sales": 2,
        },
    ]
}


def product_call(call_id="c1", arguments='{"max_price":200}'):
    return {
        "id": call_id,
        "name": "search_products",
        "arguments": arguments,
    }


def event_names(events):
    return [name for name, _ in events]


async def test_chat_runs_tool_loop_streams_events_and_persists(users, tmp_path):
    java = FakeJava(responses={"/api/products": PRODUCT_LIST}, users=users)
    llm = FakeLLM(
        [
            {"tool_calls": [product_call()]},
            {"text": ["可以看看", "这两款。"]},
        ]
    )

    async with make_client(tmp_path, java=java, llm=llm) as (client, app):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "200 元以内推荐一下"}
        )

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        events = parse_sse(response.text)
        assert event_names(events) == [
            "meta",
            "status",
            "status",
            "delta",
            "delta",
            "cards",
            "done",
        ]
        meta = events[0][1]
        assert set(meta) == {"conversation_id", "message_id"}
        assert events[1][1] == {"text": "正在思考"}
        assert events[2][1] == {"text": "正在查询商品"}
        assert [data["text"] for name, data in events if name == "delta"] == [
            "可以看看",
            "这两款。",
        ]
        cards = events[5][1]["cards"]
        assert [card["id"] for card in cards] == [1, 4]
        assert cards[0]["price_min"] == "59.00"
        assert all(card["type"] == "product" for card in cards)
        assert events[-1][1]["status"] == "complete"

        # Model sees tool output, never the user's bearer token or identity field.
        first_call, second_call = llm.seen_messages
        assert first_call[0]["role"] == "system"
        assert first_call[1] == {"role": "user", "content": "200 元以内推荐一下"}
        tool_message = second_call[-1]
        assert tool_message["role"] == "tool"
        assert "纯棉圆领T恤" in tool_message["content"]
        assert "token-a" not in tool_message["content"]
        assert "user_id" not in tool_message["content"]
        assert "search_products" in [spec["function"]["name"] for spec in llm.seen_tools[0]]
        assert java.calls[-1] == (
            "token-a",
            "/api/products",
            {"pageNum": 1, "pageSize": 100},
        )

        # Persisted as one complete assistant message with server-built cards.
        async with app.state.db.session_factory() as session:
            rows = (
                await session.scalars(select(Message).order_by(Message.id.asc()))
            ).all()
        assert [(m.role, m.status) for m in rows] == [
            ("user", "complete"),
            ("assistant", "complete"),
        ]
        assert rows[1].content == "可以看看这两款。"
        assert rows[1].cards == cards
        assert rows[1].tool_calls[0]["name"] == "search_products"
        assert rows[1].tool_calls[0]["status"] == "ok"

        history = await client.get(
            f"/v1/conversations/{meta['conversation_id']}/messages", headers=auth()
        )
        assert history.status_code == 200
        body = history.json()
        assert body["conversation"]["title"] == "200 元以内推荐一下"
        assert [m["role"] for m in body["messages"]] == ["user", "assistant"]
        assert body["messages"][1]["cards"] == cards

        listing = await client.get("/v1/conversations", headers=auth())
        assert [c["id"] for c in listing.json()] == [meta["conversation_id"]]


async def test_conversation_continuity_and_owner_isolation(users, tmp_path):
    llm = FakeLLM(
        [
            {"text": ["你好，我是导购。"]},
            {"text": ["你刚才问好。"]},
            {"text": ["另一位用户。"]},
        ]
    )
    java = FakeJava(users=users)

    async with make_client(tmp_path, java=java, llm=llm) as (client, _app):
        first = await client.post(
            "/v1/chat", headers=auth("token-a"), json={"message": "你好"}
        )
        conversation_id = parse_sse(first.text)[0][1]["conversation_id"]

        second = await client.post(
            "/v1/chat",
            headers=auth("token-a"),
            json={"message": "我刚才说了什么", "conversation_id": conversation_id},
        )
        assert parse_sse(second.text)[-1][0] == "done"
        assert [m["role"] for m in llm.seen_messages[1]] == [
            "system",
            "user",
            "assistant",
            "user",
        ]
        assert llm.seen_messages[1][2]["content"] == "你好，我是导购。"

        assert (await client.get("/v1/conversations", headers=auth("token-b"))).json() == []
        path = f"/v1/conversations/{conversation_id}/messages"
        assert (await client.get(path, headers=auth("token-b"))).status_code == 404
        assert (await client.delete(path.rsplit("/", 1)[0], headers=auth("token-b"))).status_code == 404
        denied = await client.post(
            "/v1/chat",
            headers=auth("token-b"),
            json={"message": "偷看", "conversation_id": conversation_id},
        )
        assert denied.status_code == 404
        assert len(llm.seen_messages) == 2


async def test_delete_conversation_removes_messages(users, tmp_path):
    llm = FakeLLM([{"text": ["好的。"]}])
    async with make_client(tmp_path, java=FakeJava(users=users), llm=llm) as (
        client,
        app,
    ):
        first = await client.post(
            "/v1/chat", headers=auth(), json={"message": "你好"}
        )
        conversation_id = parse_sse(first.text)[0][1]["conversation_id"]

        deleted = await client.delete(
            f"/v1/conversations/{conversation_id}", headers=auth()
        )
        assert deleted.status_code == 204
        assert (await client.get("/v1/conversations", headers=auth())).json() == []
        assert (
            await client.get(
                f"/v1/conversations/{conversation_id}/messages", headers=auth()
            )
        ).status_code == 404
        async with app.state.db.session_factory() as session:
            rows = (await session.scalars(select(Message))).all()
        assert rows == []


async def test_llm_failure_without_text_leaves_no_empty_bubble(users, tmp_path):
    llm = FakeLLM([LLMError("模型服务暂时不可用，请稍后再试")])
    async with make_client(tmp_path, java=FakeJava(users=users), llm=llm) as (
        client,
        _app,
    ):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "推荐一下"}
        )
        events = parse_sse(response.text)

        assert event_names(events) == ["meta", "status", "error"]
        assert events[-1][1]["code"] == "llm_unavailable"
        conversation_id = events[0][1]["conversation_id"]
        history = await client.get(
            f"/v1/conversations/{conversation_id}/messages", headers=auth()
        )
        assert [m["role"] for m in history.json()["messages"]] == ["user"]


async def test_llm_failure_keeps_partial_text_as_interrupted(users, tmp_path):
    llm = FakeLLM(
        [
            {
                "text": ["先看这几款："],
                "error": LLMError("模型服务暂时不可用，请稍后再试"),
            }
        ]
    )
    async with make_client(tmp_path, java=FakeJava(users=users), llm=llm) as (
        client,
        _app,
    ):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "推荐一下"}
        )
        events = parse_sse(response.text)

        assert event_names(events) == ["meta", "status", "delta", "error"]
        conversation_id = events[0][1]["conversation_id"]
        history = await client.get(
            f"/v1/conversations/{conversation_id}/messages", headers=auth()
        )
        assistant = history.json()["messages"][1]
        assert assistant["content"] == "先看这几款："
        assert assistant["status"] == "interrupted"


async def test_java_unauthorized_mid_run_ends_with_unauthorized_event(users, tmp_path):
    java = FakeJava(
        errors={"/api/products": JavaUnauthorized()},
        users=users,
    )
    llm = FakeLLM([{"tool_calls": [product_call()]}, {"text": ["不应出现"]}])

    async with make_client(tmp_path, java=java, llm=llm) as (client, _app):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "推荐"}
        )
        events = parse_sse(response.text)

        assert events[-1] == (
            "error",
            {"code": "unauthorized", "message": "登录已过期，请重新登录"},
        )
        assert "done" not in event_names(events)
        assert len(llm.seen_messages) == 1

        conversation_id = parse_sse(response.text)[0][1]["conversation_id"]
        history = await client.get(
            f"/v1/conversations/{conversation_id}/messages", headers=auth()
        )
        assert [m["role"] for m in history.json()["messages"]] == ["user"]


async def test_tool_denial_is_explained_by_model_without_leaking_data(users, tmp_path):
    java = FakeJava(
        errors={
            "/api/orders/202612019999": JavaAPIError(
                "无权访问", status_code=403, code=403
            )
        },
        users=users,
    )
    llm = FakeLLM(
        [
            {
                "tool_calls": [
                    {
                        "id": "c1",
                        "name": "get_my_order",
                        "arguments": '{"order_no":"202612019999"}',
                    }
                ]
            },
            {"text": ["订单不存在或无权查看。"]},
        ]
    )
    async with make_client(tmp_path, java=java, llm=llm) as (client, _app):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "查订单 202612019999"}
        )
        events = parse_sse(response.text)

        assert event_names(events) == ["meta", "status", "status", "delta", "done"]
        tool_message = llm.seen_messages[1][-1]
        assert json.loads(tool_message["content"])["error"] == "订单不存在或无权查看"
        assert "无权访问" not in response.text


async def test_tool_round_limit_is_reported_in_stream(users, tmp_path):
    def again():
        return [
            {
                "id": "call",
                "name": "list_categories",
                "arguments": "{}",
            }
        ]

    java = FakeJava(responses={"/api/categories/tree": []}, users=users)
    llm = FakeLLM(
        [
            {"tool_calls": again},
            {"tool_calls": again},
            {"tool_calls": again},
        ]
    )
    async with make_client(
        tmp_path, java=java, llm=llm, max_tool_rounds=2
    ) as (client, _app):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "一直查"}
        )
        events = parse_sse(response.text)

        assert len(llm.seen_messages) == 3
        assert len([c for c in java.calls if c[1] == "/api/categories/tree"]) == 2
        assert events[-1][0] == "done"
        assert "查询步骤太多" in events[-2][1]["text"]


async def test_conversation_lock_rejects_parallel_generation(users, tmp_path):
    llm = FakeLLM([{"text": ["第一次回答。"]}])
    async with make_client(tmp_path, java=FakeJava(users=users), llm=llm) as (
        client,
        app,
    ):
        first = await client.post(
            "/v1/chat", headers=auth(), json={"message": "你好"}
        )
        conversation_id = parse_sse(first.text)[0][1]["conversation_id"]
        app.state.active_runs.acquire(conversation_id)

        blocked = await client.post(
            "/v1/chat",
            headers=auth(),
            json={"message": "再来一次", "conversation_id": conversation_id},
        )

        assert blocked.status_code == 409
        assert len(llm.seen_messages) == 1
        async with app.state.db.session_factory() as session:
            rows = (await session.scalars(select(Message))).all()
        assert len(rows) == 2


async def test_chat_input_validation(users, tmp_path):
    llm = FakeLLM([{"text": ["好的。"]}])
    async with make_client(
        tmp_path,
        java=FakeJava(users=users),
        llm=llm,
        max_message_chars=10,
    ) as (client, _app):
        blank = await client.post(
            "/v1/chat", headers=auth(), json={"message": "   "}
        )
        too_long = await client.post(
            "/v1/chat", headers=auth(), json={"message": "一" * 11}
        )
        extra = await client.post(
            "/v1/chat",
            headers=auth(),
            json={"message": "你好", "user_id": 99},
        )
        missing = await client.post(
            "/v1/chat",
            headers=auth(),
            json={"message": "你好", "conversation_id": 999},
        )
        assert [r.status_code for r in (blank, too_long, extra, missing)] == [
            422,
            422,
            422,
            404,
        ]
        assert llm.seen_messages == []


async def test_rate_limit_and_unconfigured_model(users, tmp_path):
    llm = FakeLLM([{"text": ["好的。"]}])
    async with make_client(
        tmp_path / "limited",
        java=FakeJava(users=users),
        llm=llm,
        rate_limit_per_minute=1,
    ) as (client, _app):
        ok = await client.post("/v1/chat", headers=auth(), json={"message": "你好"})
        assert ok.status_code == 200
        limited = await client.post(
            "/v1/chat", headers=auth(), json={"message": "再来"}
        )
        assert limited.status_code == 429

    disabled = FakeLLM([], configured=False)
    async with make_client(
        tmp_path / "disabled", java=FakeJava(users=users), llm=disabled
    ) as (client, _app):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "你好"}
        )
        assert response.status_code == 503
        assert disabled.seen_messages == []


async def test_missing_or_invalid_token_is_rejected(tmp_path):
    java = FakeJava(users={})
    llm = FakeLLM([{"text": ["不应调用"]}])
    async with make_client(tmp_path, java=java, llm=llm) as (client, _app):
        no_token = await client.post("/v1/chat", json={"message": "你好"})
        bad_token = await client.get("/v1/conversations", headers=auth("bad"))
        health = await client.get("/health")

        assert no_token.status_code == 401
        assert bad_token.status_code == 401
        assert health.status_code == 200
        assert java.calls == []
        assert llm.seen_messages == []


async def test_abandoned_streaming_draft_is_shown_as_interrupted(users, tmp_path):
    llm = FakeLLM([{"text": ["好的。"]}])
    async with make_client(tmp_path, java=FakeJava(users=users), llm=llm) as (
        client,
        app,
    ):
        first = await client.post(
            "/v1/chat", headers=auth(), json={"message": "你好"}
        )
        conversation_id = parse_sse(first.text)[0][1]["conversation_id"]
        async with app.state.db.session_factory() as session:
            session.add(
                Message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content="只写了一半",
                    status="streaming",
                )
            )
            await session.commit()

        history = await client.get(
            f"/v1/conversations/{conversation_id}/messages", headers=auth()
        )
        last = history.json()["messages"][-1]
        assert last["content"] == "只写了一半"
        assert last["status"] == "interrupted"


GUIDE_SOURCE = KnowledgeSource(
    id="chunk-care-1",
    document_id="care",
    title="新衣服怎么洗和保养",
    section="洗标优先于任何护理经验",
    version="1",
    excerpt="先看衣服内侧的洗标，再按标注处理。",
)


def guide_call(call_id="g1"):
    return {
        "id": call_id,
        "name": "search_guides",
        "arguments": '{"query":"新衣服怎么洗"}',
    }


async def test_guide_sources_are_saved_with_message_and_removed_on_delete(
    users, tmp_path
):
    guides = FakeGuides([GUIDE_SOURCE])
    llm = FakeLLM(
        [
            {"tool_calls": [guide_call()]},
            {"text": ["先看衣服内侧的洗标。"]},
        ]
    )

    async with make_client(
        tmp_path,
        java=FakeJava(users=users),
        llm=llm,
        guide_retriever=guides,
    ) as (client, app):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "新衣服怎么洗"}
        )
        events = parse_sse(response.text)

        assert event_names(events) == [
            "meta",
            "status",
            "status",
            "delta",
            "sources",
            "done",
        ]
        assert events[2][1] == {"text": "正在查阅购物指南"}
        assert events[4][1] == {"sources": [GUIDE_SOURCE.as_dict()]}
        conversation_id = events[0][1]["conversation_id"]

        history = await client.get(
            f"/v1/conversations/{conversation_id}/messages", headers=auth()
        )
        assistant = history.json()["messages"][1]
        assert assistant["sources"] == [GUIDE_SOURCE.as_dict()]

        async with app.state.db.session_factory() as session:
            rows = (
                await session.scalars(select(MessageSource).order_by(MessageSource.id))
            ).all()
        assert len(rows) == 1
        assert rows[0].chunk_id == GUIDE_SOURCE.id
        assert rows[0].excerpt == GUIDE_SOURCE.excerpt

        deleted = await client.delete(
            f"/v1/conversations/{conversation_id}", headers=auth()
        )
        assert deleted.status_code == 204
        async with app.state.db.session_factory() as session:
            assert (await session.scalars(select(MessageSource))).all() == []


async def test_interrupted_answer_does_not_persist_supplied_sources(users, tmp_path):
    guides = FakeGuides([GUIDE_SOURCE])
    llm = FakeLLM(
        [
            {"tool_calls": [guide_call()]},
            {
                "text": ["先看洗标，"],
                "error": LLMError("模型服务暂时不可用，请稍后再试"),
            },
        ]
    )

    async with make_client(
        tmp_path,
        java=FakeJava(users=users),
        llm=llm,
        guide_retriever=guides,
    ) as (client, app):
        response = await client.post(
            "/v1/chat", headers=auth(), json={"message": "新衣服怎么洗"}
        )
        events = parse_sse(response.text)
        assert event_names(events) == [
            "meta",
            "status",
            "status",
            "delta",
            "error",
        ]
        conversation_id = events[0][1]["conversation_id"]

        history = await client.get(
            f"/v1/conversations/{conversation_id}/messages", headers=auth()
        )
        assistant = history.json()["messages"][1]
        assert assistant["status"] == "interrupted"
        assert assistant["content"] == "先看洗标，"
        assert assistant["sources"] == []
        async with app.state.db.session_factory() as session:
            assert (await session.scalars(select(MessageSource))).all() == []
