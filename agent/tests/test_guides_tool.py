import pytest

from app.rag.models import GuideUnavailable, KnowledgeSource
from app.tools import ToolContext, ToolError, build_registry
from tests.fakes import FakeGuides, FakeJava

SOURCE = KnowledgeSource(
    id="chunk-1",
    document_id="care",
    title="新衣服怎么洗和保养",
    section="洗标优先于任何护理经验",
    version="1",
    excerpt="先看衣服内侧的洗标。",
)


async def test_search_guides_returns_excerpt_and_snapshot():
    guides = FakeGuides([SOURCE])
    registry = build_registry(guides)
    outcome = await registry.execute(
        "search_guides",
        {"query": "棉质衣服怎么洗", "limit": 2},
        ToolContext(token="tok", java=FakeJava(), guides=guides),
    )

    assert guides.queries == [("棉质衣服怎么洗", 2)]
    assert outcome.sources == [SOURCE]
    assert outcome.cards == []
    assert outcome.data["guides"][0]["section"] == SOURCE.section
    assert "chunk-1" not in outcome.data["guides"][0]


async def test_search_guides_no_match_has_no_sources():
    guides = FakeGuides([])
    registry = build_registry(guides)
    outcome = await registry.execute(
        "search_guides",
        {"query": "怎么选礼物"},
        ToolContext(token="tok", java=FakeJava(), guides=guides),
    )

    assert outcome.sources == []
    assert outcome.data["guides"] == []


async def test_search_guides_failure_is_recoverable_tool_error():
    guides = FakeGuides(error=GuideUnavailable("missing index"))
    registry = build_registry(guides)

    with pytest.raises(ToolError, match="暂时不可用"):
        await registry.execute(
            "search_guides",
            {"query": "怎么洗"},
            ToolContext(token="tok", java=FakeJava(), guides=guides),
        )


def test_search_guides_is_not_offered_without_retriever():
    assert "search_guides" not in build_registry().names()
    assert "search_guides" in build_registry(FakeGuides()).names()
