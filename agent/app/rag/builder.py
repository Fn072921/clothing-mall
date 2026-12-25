import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from app.knowledge import load_documents
from app.rag.documents import CHUNKER_VERSION, GuideChunk, chunk_documents
from app.rag.embedding import Embedder
from app.rag.manifest import (
    MANIFEST_NAME,
    SCHEMA_VERSION,
    ActiveGuideIndex,
    GuideIndexManifest,
    activate_index,
    new_version_name,
)
from app.rag.models import GuideUnavailable

COLLECTION_NAME = "guides"


class VectorWriter(Protocol):
    def write(
        self,
        directory: Path,
        collection: str,
        chunks: list[GuideChunk],
        vectors: list[list[float]],
    ) -> None: ...


def build_guide_index(
    root: Path,
    guides_directory: Path,
    embedder: Embedder,
    *,
    writer: VectorWriter | None = None,
) -> ActiveGuideIndex:
    documents = load_documents(guides_directory)
    chunks = chunk_documents(documents)
    if not chunks:
        raise ValueError("guides produced no chunks")
    sources = {document.id: document.content_hash for document in documents}
    content_digest = _content_digest(sources, embedder.contract)
    version = new_version_name(content_digest)
    directory = root / version
    if directory.exists():
        raise GuideUnavailable("索引版本目录已存在，请重试")
    vectors = embedder.embed_documents([chunk.embed_text for chunk in chunks])
    if len(vectors) != len(chunks):
        raise GuideUnavailable("嵌入数量与指南分块数量不一致")
    dimension = int(embedder.contract.get("dimension", 0))
    if dimension <= 0 or any(len(vector) != dimension for vector in vectors):
        raise GuideUnavailable("嵌入维度与模型契约不一致")

    root.mkdir(parents=True, exist_ok=True)
    directory.mkdir()
    (writer or ChromaVectorWriter()).write(
        directory, COLLECTION_NAME, chunks, vectors
    )
    manifest = GuideIndexManifest(
        schema_version=SCHEMA_VERSION,
        version=version,
        created_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        collection=COLLECTION_NAME,
        chunker_version=CHUNKER_VERSION,
        chunk_count=len(chunks),
        document_count=len(documents),
        embedding=dict(embedder.contract),
        sources=sources,
    )
    (directory / MANIFEST_NAME).write_text(
        json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return activate_index(root, directory)


class ChromaVectorWriter:
    def write(
        self,
        directory: Path,
        collection: str,
        chunks: list[GuideChunk],
        vectors: list[list[float]],
    ) -> None:
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
        except ImportError as exc:
            raise GuideUnavailable("chromadb 未安装，无法构建指南索引") from exc
        settings = ChromaSettings(anonymized_telemetry=False)
        client = chromadb.PersistentClient(path=str(directory), settings=settings)
        store = client.create_collection(
            name=collection,
            metadata={"hnsw:space": "cosine"},
        )
        batch_size = 100
        for start in range(0, len(chunks), batch_size):
            part = chunks[start : start + batch_size]
            store.add(
                ids=[chunk.id for chunk in part],
                embeddings=vectors[start : start + batch_size],
                documents=[chunk.text for chunk in part],
                metadatas=[
                    {
                        "document_id": chunk.document_id,
                        "title": chunk.title,
                        "section": chunk.section,
                        "version": chunk.version,
                        "content_hash": chunk.content_hash,
                    }
                    for chunk in part
                ],
            )


def _content_digest(
    sources: dict[str, str], embedding: dict[str, Any]
) -> str:
    payload = {
        "sources": sources,
        "embedding": embedding,
        "chunker": CHUNKER_VERSION,
        "schema": SCHEMA_VERSION,
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
