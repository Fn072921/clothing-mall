"""Build an immutable guide index and activate it for the next server start.

    cd agent
    .venv/Scripts/python.exe -m app.rag.build
"""

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.config import Settings
from app.rag.builder import build_guide_index
from app.rag.embedding import FastEmbedder
from app.rag.models import GuideUnavailable


def main(argv: list[str] | None = None) -> int:
    settings = Settings()
    parser = argparse.ArgumentParser(description="Build the store guide vector index")
    parser.add_argument(
        "--guides-dir",
        type=Path,
        default=settings.knowledge_dir / "guides",
        help="directory containing guide markdown files",
    )
    parser.add_argument(
        "--index-root",
        type=Path,
        default=settings.guide_index_root,
        help="directory containing versioned indexes and current.json",
    )
    parser.add_argument("--model", default=settings.embedding_model)
    parser.add_argument("--dimension", type=int, default=settings.embedding_dimension)
    parser.add_argument(
        "--cache-dir", type=Path, default=settings.embedding_cache_dir
    )
    args = parser.parse_args(argv)

    embedder = FastEmbedder(
        model_name=args.model,
        dimension=args.dimension,
        cache_dir=args.cache_dir,
        local_files_only=False,
    )
    try:
        active = build_guide_index(args.index_root, args.guides_dir, embedder)
    except (GuideUnavailable, ValueError, OSError) as exc:
        print(f"build failed: {exc}", file=sys.stderr)
        return 1
    manifest = active.manifest
    print(
        f"index {manifest.version}: {manifest.document_count} guides, "
        f"{manifest.chunk_count} chunks"
    )
    print(f"manifest: {active.directory / 'manifest.json'}")
    print("restart the Agent service to use this index")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
