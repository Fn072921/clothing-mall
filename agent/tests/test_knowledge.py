import json
from pathlib import Path

import pytest

from app.config import PROJECT_ROOT
from app.knowledge import KnowledgeConfigError, load_documents, load_policies
from app.prompts import build_system_prompt
from app.rag.builder import build_guide_index
from app.rag.documents import CHUNKER_VERSION, MAX_CHUNK_CHARS, chunk_documents
from app.rag.manifest import (
    MANIFEST_NAME,
    POINTER_NAME,
    check_compatible,
    load_active_index,
)
from app.rag.models import GuideUnavailable

GUIDES = PROJECT_ROOT / "knowledge" / "guides"


class FakeEmbedder:
    def __init__(self, dimension=3):
        self._dimension = dimension

    @property
    def contract(self):
        return {"model": "fake", "dimension": self._dimension}

    def embed_documents(self, texts):
        return [self._vector(text) for text in texts]

    def embed_query(self, text):
        return self._vector(text)

    def _vector(self, text):
        values = [0.0] * self._dimension
        values[0] = 1.0
        values[1] = float(len(text) % 7)
        return values


class FakeWriter:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = []

    def write(self, directory, collection, chunks, vectors):
        self.calls.append((directory, collection, len(chunks), len(vectors)))
        if self.fail:
            raise RuntimeError("writer failed")
        (directory / "vectors.txt").write_text("immutable", encoding="utf-8")


def test_policies_are_loaded_from_files_and_rendered_into_prompt():
    policies = load_policies(PROJECT_ROOT / "knowledge" / "policies")

    assert {policy.id for policy in policies} == {"payment", "returns", "shipping"}
    prompt = build_system_prompt(policies)
    assert "满 99 元包邮" in prompt
    assert "7 天无理由退换" in prompt
    assert "模拟支付" in prompt
    assert "{policies}" not in prompt


def test_invalid_policy_file_is_rejected(tmp_path):
    (tmp_path / "broken.md").write_text(
        "---\nid: broken\ntitle: 缺少版本\n---\n正文", encoding="utf-8"
    )

    with pytest.raises(KnowledgeConfigError, match="version"):
        load_policies(tmp_path)


def test_guides_chunk_deterministically_within_budget():
    documents = load_documents(GUIDES)
    chunks = chunk_documents(documents)
    again = chunk_documents(documents)

    assert len(documents) >= 5
    assert len(chunks) >= len(documents) * 3
    assert [chunk.id for chunk in chunks] == [chunk.id for chunk in again]
    assert all(0 < len(chunk.text) <= MAX_CHUNK_CHARS for chunk in chunks)
    assert all(chunk.title in chunk.embed_text for chunk in chunks)
    assert len({chunk.id for chunk in chunks}) == len(chunks)


def test_build_activates_only_after_complete_manifest(tmp_path):
    writer = FakeWriter()
    active = build_guide_index(
        tmp_path, GUIDES, FakeEmbedder(), writer=writer
    )

    assert active.directory.name == active.manifest.version
    assert active.manifest.chunk_count == writer.calls[0][2]
    assert active.manifest.chunker_version == CHUNKER_VERSION
    pointer = json.loads((tmp_path / POINTER_NAME).read_text(encoding="utf-8"))
    assert pointer["version"] == active.manifest.version
    assert json.loads((active.directory / MANIFEST_NAME).read_text())["sources"]
    assert load_active_index(tmp_path).directory == active.directory


def test_rebuild_does_not_modify_active_version_and_failed_build_keeps_it(tmp_path):
    first = build_guide_index(tmp_path, GUIDES, FakeEmbedder(), writer=FakeWriter())
    first_vector = (first.directory / "vectors.txt").read_bytes()

    second = build_guide_index(tmp_path, GUIDES, FakeEmbedder(), writer=FakeWriter())
    assert second.directory != first.directory
    assert load_active_index(tmp_path).directory == second.directory
    assert (first.directory / "vectors.txt").read_bytes() == first_vector

    with pytest.raises(RuntimeError, match="writer failed"):
        build_guide_index(
            tmp_path, GUIDES, FakeEmbedder(), writer=FakeWriter(fail=True)
        )

    assert load_active_index(tmp_path).directory == second.directory
    assert (second.directory / MANIFEST_NAME).is_file()


def test_compatibility_checks_content_model_and_chunker(tmp_path):
    active = build_guide_index(tmp_path, GUIDES, FakeEmbedder(), writer=FakeWriter())
    manifest = active.manifest
    sources = manifest.sources

    check_compatible(
        manifest,
        embedding=FakeEmbedder().contract,
        chunker_version=CHUNKER_VERSION,
        source_hashes=sources,
    )
    with pytest.raises(GuideUnavailable, match="指南文件"):
        check_compatible(
            manifest,
            embedding=FakeEmbedder().contract,
            chunker_version=CHUNKER_VERSION,
            source_hashes={**sources, "care": "changed"},
        )
    with pytest.raises(GuideUnavailable, match="嵌入模型"):
        check_compatible(
            manifest,
            embedding={"model": "other", "dimension": 3},
            chunker_version=CHUNKER_VERSION,
            source_hashes=sources,
        )


def test_tampered_manifest_is_refused(tmp_path):
    active = build_guide_index(tmp_path, GUIDES, FakeEmbedder(), writer=FakeWriter())
    manifest_path = active.directory / MANIFEST_NAME
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw["chunk_count"] += 1
    manifest_path.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(GuideUnavailable, match="校验失败"):
        load_active_index(tmp_path)


def test_missing_pointer_disables_index(tmp_path):
    with pytest.raises(GuideUnavailable, match="尚未构建"):
        load_active_index(Path(tmp_path) / "empty")


def test_missing_active_index_disables_guide_retriever(tmp_path):
    from app.config import Settings
    from app.rag.service import create_guide_retriever

    settings = Settings(guide_index_root=tmp_path / "indexes")

    assert create_guide_retriever(settings) is None
