import logging

from app.config import Settings
from app.knowledge import KnowledgeConfigError, load_documents
from app.rag.documents import CHUNKER_VERSION
from app.rag.embedding import FastEmbedder
from app.rag.manifest import check_compatible, load_active_index
from app.rag.models import GuideUnavailable
from app.rag.retriever import ChromaGuideRetriever

logger = logging.getLogger(__name__)


def create_guide_retriever(settings: Settings) -> ChromaGuideRetriever | None:
    """Open the active immutable index. Failure disables only the guide tool."""
    try:
        index = load_active_index(settings.guide_index_root)
        guides = load_documents(settings.knowledge_dir / "guides")
        embedder = FastEmbedder(
            model_name=settings.embedding_model,
            dimension=settings.embedding_dimension,
            cache_dir=settings.embedding_cache_dir,
            local_files_only=True,
        )
        check_compatible(
            index.manifest,
            embedding=embedder.contract,
            chunker_version=CHUNKER_VERSION,
            source_hashes={guide.id: guide.content_hash for guide in guides},
        )
        embedder.ensure_ready()
        retriever = ChromaGuideRetriever(
            index,
            embedder,
            max_results=settings.guide_top_k,
            min_similarity=settings.guide_min_similarity,
        )
    except (GuideUnavailable, KnowledgeConfigError) as exc:
        logger.warning("guide retrieval disabled: %s", exc)
        return None
    logger.info(
        "guide retrieval ready: index=%s chunks=%s",
        index.manifest.version,
        index.manifest.chunk_count,
    )
    return retriever
