import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.rag.embedding import Embedder
from app.rag.manifest import ActiveGuideIndex
from app.rag.models import GuideUnavailable, KnowledgeSource


class ChromaGuideRetriever:
    """Reads one immutable guide index and embeds queries on a serial worker."""

    def __init__(
        self,
        index: ActiveGuideIndex,
        embedder: Embedder,
        *,
        max_results: int = 3,
        min_similarity: float = 0.3,
    ) -> None:
        self.index = index
        self.embedder = embedder
        self.max_results = max_results
        self.min_similarity = min_similarity
        self._collection = _open_collection(index)
        self._executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="guide-search"
        )
        self._closed = False

    async def search(
        self, query: str, limit: int | None = None
    ) -> list[KnowledgeSource]:
        if self._closed:
            raise GuideUnavailable("指南检索已关闭")
        count = min(limit or self.max_results, self.max_results)
        if count <= 0:
            return []
        loop = asyncio.get_running_loop()
        try:
            return await loop.run_in_executor(
                self._executor, self._search_sync, query, count
            )
        except GuideUnavailable:
            raise
        except Exception as exc:
            raise GuideUnavailable("指南检索暂时不可用") from exc

    def _search_sync(self, query: str, limit: int) -> list[KnowledgeSource]:
        vector = self.embedder.embed_query(query)
        available = self._collection.count()
        if available <= 0:
            return []
        raw = self._collection.query(
            query_embeddings=[vector],
            n_results=min(limit, available),
            include=["documents", "metadatas", "distances"],
        )
        ids = (raw.get("ids") or [[]])[0]
        documents = (raw.get("documents") or [[]])[0]
        metadatas = (raw.get("metadatas") or [[]])[0]
        distances = (raw.get("distances") or [[]])[0]
        sources: list[KnowledgeSource] = []
        seen: set[str] = set()
        for chunk_id, text, meta, distance in zip(
            ids, documents, metadatas, distances, strict=False
        ):
            if chunk_id in seen or not isinstance(meta, dict):
                continue
            similarity = 1.0 - float(distance)
            if similarity < self.min_similarity:
                continue
            seen.add(chunk_id)
            sources.append(
                KnowledgeSource(
                    id=str(chunk_id),
                    document_id=str(meta.get("document_id") or ""),
                    title=str(meta.get("title") or ""),
                    section=str(meta.get("section") or ""),
                    version=str(meta.get("version") or ""),
                    excerpt=str(text or ""),
                )
            )
        return sources

    async def aclose(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._executor.shutdown(wait=False, cancel_futures=True)


def _open_collection(index: ActiveGuideIndex):
    try:
        import chromadb
        from chromadb.config import Settings as ChromaSettings
    except ImportError as exc:
        raise GuideUnavailable("chromadb 未安装") from exc
    try:
        settings = ChromaSettings(anonymized_telemetry=False)
        client = chromadb.PersistentClient(path=str(index.directory), settings=settings)
        return client.get_collection(index.manifest.collection)
    except Exception as exc:
        raise GuideUnavailable("无法打开指南索引") from exc
