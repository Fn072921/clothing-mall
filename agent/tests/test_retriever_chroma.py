import pytest

from app.rag.builder import build_guide_index
from app.rag.retriever import ChromaGuideRetriever


class KeywordEmbedder:
    def __init__(self):
        self.queries = []

    @property
    def contract(self):
        return {"model": "keyword-test", "dimension": 3}

    def embed_documents(self, texts):
        return [self._vector(text) for text in texts]

    def embed_query(self, query):
        self.queries.append(query)
        return self._vector(query)

    def _vector(self, text):
        if "清洗" in text or "洗护" in text:
            return [1.0, 0.0, 0.0]
        if "送礼" in text:
            return [0.0, 1.0, 0.0]
        return [0.0, 0.0, 1.0]


@pytest.mark.integration
async def test_chroma_retriever_returns_matching_guide_snapshot(tmp_path):
    guides = tmp_path / "guides"
    guides.mkdir()
    (guides / "care.md").write_text(
        "---\nid: care\ntitle: 洗护\nversion: '2'\n---\n\n"
        "## 清洗前先看洗标\n\n清洗前先看衣服内侧的洗标，按标注处理。\n",
        encoding="utf-8",
    )
    (guides / "gift.md").write_text(
        "---\nid: gift\ntitle: 送礼\nversion: '1'\n---\n\n"
        "## 先确认尺码\n\n送礼前先确认对方的尺码和风格偏好。\n",
        encoding="utf-8",
    )
    embedder = KeywordEmbedder()
    active = build_guide_index(tmp_path / "indexes", guides, embedder)
    retriever = ChromaGuideRetriever(
        active, embedder, max_results=3, min_similarity=0.5
    )
    try:
        results = await retriever.search("这件衣服怎么洗护", limit=2)
    finally:
        await retriever.aclose()

    assert len(results) == 1
    source = results[0]
    assert source.document_id == "care"
    assert source.title == "洗护"
    assert source.section == "清洗前先看洗标"
    assert source.version == "2"
    assert "洗标" in source.excerpt
    assert embedder.queries == ["这件衣服怎么洗护"]


@pytest.mark.integration
async def test_chroma_retriever_returns_nothing_below_threshold(tmp_path):
    guides = tmp_path / "guides"
    guides.mkdir()
    (guides / "care.md").write_text(
        "---\nid: care\ntitle: 洗护\nversion: '1'\n---\n\n"
        "## 清洗\n\n按洗标处理。\n",
        encoding="utf-8",
    )
    embedder = KeywordEmbedder()
    active = build_guide_index(tmp_path / "indexes", guides, embedder)
    retriever = ChromaGuideRetriever(
        active, embedder, max_results=2, min_similarity=0.9
    )
    try:
        results = await retriever.search("送礼怎么选", limit=2)
    finally:
        await retriever.aclose()

    assert results == []
