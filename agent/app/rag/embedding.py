import threading
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Protocol

from app.rag.models import GuideUnavailable

DEFAULT_EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
DEFAULT_EMBEDDING_DIMENSION = 512


class Embedder(Protocol):
    @property
    def contract(self) -> dict[str, str | int | bool]: ...

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedder:
    """Local ONNX embeddings. The model is loaded from cache; serving never downloads."""

    def __init__(
        self,
        *,
        model_name: str = DEFAULT_EMBEDDING_MODEL,
        dimension: int = DEFAULT_EMBEDDING_DIMENSION,
        cache_dir: Path,
        local_files_only: bool = True,
        threads: int = 2,
    ) -> None:
        self.model_name = model_name
        self.dimension = dimension
        self.cache_dir = Path(cache_dir)
        self.local_files_only = local_files_only
        self.threads = threads
        self._model = None
        self._lock = threading.Lock()

    @property
    def contract(self) -> dict[str, str | int | bool]:
        return {
            "model": self.model_name,
            "dimension": self.dimension,
            "library": _fastembed_version(),
            "query_encoding": "fastembed.query_embed",
            "document_encoding": "fastembed.passage_embed",
        }

    def ensure_ready(self) -> None:
        self._load()

    def _load(self):
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is not None:
                return self._model
            try:
                from fastembed import TextEmbedding
            except ImportError as exc:
                raise GuideUnavailable("fastembed 未安装") from exc
            try:
                self._model = TextEmbedding(
                    model_name=self.model_name,
                    cache_dir=str(self.cache_dir),
                    threads=self.threads,
                    local_files_only=self.local_files_only,
                )
            except Exception as exc:
                raise GuideUnavailable(
                    "嵌入模型未就绪；请先下载模型并构建指南索引"
                ) from exc
            return self._model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load()
        try:
            vectors = [list(map(float, v)) for v in model.passage_embed(texts)]
        except Exception as exc:
            raise GuideUnavailable("生成文档向量失败") from exc
        return self._checked(vectors)

    def embed_query(self, text: str) -> list[float]:
        model = self._load()
        try:
            vector = next(iter(model.query_embed([text])))
        except Exception as exc:
            raise GuideUnavailable("生成查询向量失败") from exc
        return self._checked([list(map(float, vector))])[0]

    def _checked(self, vectors: list[list[float]]) -> list[list[float]]:
        for vector in vectors:
            if len(vector) != self.dimension:
                raise GuideUnavailable(
                    f"嵌入维度不匹配：期望 {self.dimension}，实际 {len(vector)}"
                )
        return vectors


def _fastembed_version() -> str:
    try:
        return version("fastembed")
    except PackageNotFoundError:
        return "unknown"
