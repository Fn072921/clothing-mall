from sqlalchemy import select

from app.db import RunMetric
from app.llm import LLMError
from tests.conftest import auth, make_client
from tests.fakes import FakeJava, FakeLLM

SEARCH_CALL = {"id": "c1", "name": "search_products", "arguments": "{}"}


async def _single_metric(app):
    async with app.state.db.session_factory() as session:
        return list(await session.scalars(select(RunMetric)))


async def test_completed_turn_records_tokens_rounds_and_latency(users, tmp_path):
    java = FakeJava(responses={"/api/products": {"list": []}}, users=users)
    llm = FakeLLM(
        [
            {"tool_calls": [SEARCH_CALL], "usage": {"prompt_tokens": 900, "completion_tokens": 12}},
            {"text": ["没有符合条件的商品。"], "usage": {"prompt_tokens": 950, "completion_tokens": 20}},
        ]
    )

    async with make_client(tmp_path, java=java, llm=llm) as (client, app):
        response = await client.post(
            "/v1/chat", json={"message": "有红色的吗"}, headers=auth()
        )
        assert response.status_code == 200
        rows = await _single_metric(app)

    assert len(rows) == 1
    row = rows[0]
    assert row.status == "complete"
    assert (row.prompt_tokens, row.completion_tokens, row.total_tokens) == (1850, 32, 1882)
    assert (row.tool_rounds, row.tool_calls, row.tool_errors) == (1, 1, 0)
    assert row.total_ms >= 0
    assert row.model == app.state.settings.llm_model


async def test_failed_turn_is_recorded_as_interrupted(users, tmp_path):
    java = FakeJava(users=users)
    llm = FakeLLM([LLMError("模型服务暂时不可用，请稍后再试")])

    async with make_client(tmp_path, java=java, llm=llm) as (client, app):
        response = await client.post(
            "/v1/chat", json={"message": "你好"}, headers=auth()
        )
        assert response.status_code == 200
        rows = await _single_metric(app)

    assert [row.status for row in rows] == ["interrupted"]
    assert rows[0].total_tokens == 0


async def test_tool_error_counts_without_failing_the_turn(users, tmp_path):
    java = FakeJava(
        responses={"/api/products": {}},
        errors={"/api/products": RuntimeError("boom")},
        users=users,
    )
    llm = FakeLLM(
        [
            {"tool_calls": [SEARCH_CALL], "usage": {"prompt_tokens": 800, "completion_tokens": 9}},
            {"text": ["查询失败了。"], "usage": {"prompt_tokens": 860, "completion_tokens": 14}},
        ]
    )

    async with make_client(tmp_path, java=java, llm=llm) as (client, app):
        response = await client.post(
            "/v1/chat", json={"message": "有红色的吗"}, headers=auth()
        )
        assert response.status_code == 200
        rows = await _single_metric(app)

    assert rows[0].status == "complete"
    assert (rows[0].tool_calls, rows[0].tool_errors) == (1, 1)
