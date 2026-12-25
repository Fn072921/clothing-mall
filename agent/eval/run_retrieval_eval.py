"""Retrieval-only evaluation for the local guide index.

This measures whether the expected guide section reaches top-k. It does not
call the chat model and does not measure answer correctness.

    cd agent
    .venv/Scripts/python.exe eval/run_retrieval_eval.py
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.config import Settings  # noqa: E402
from app.rag.service import create_guide_retriever  # noqa: E402
from eval.grade_retrieval import first_match_rank, summarize  # noqa: E402

QUESTIONS = ROOT / "eval" / "retrieval_questions.jsonl"
RESULTS = ROOT / "eval" / "results"


def load_questions() -> list[dict]:
    return [
        json.loads(line)
        for line in QUESTIONS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


async def run(k: int, top_k: int) -> dict:
    settings = Settings()
    retriever = create_guide_retriever(settings)
    if retriever is None:
        raise RuntimeError(
            "指南索引不可用；先运行 python -m app.rag.build 并重启/重试"
        )
    rows = []
    try:
        for question in load_questions():
            sources = await retriever.search(question["query"], limit=top_k)
            rank = first_match_rank(sources, question["expected_sections"])
            rows.append(
                {
                    "id": question["id"],
                    "query": question["query"],
                    "expected_sections": question["expected_sections"],
                    "rank": rank,
                    "returned": [
                        {"title": source.title, "section": source.section}
                        for source in sources
                    ],
                }
            )
    finally:
        await retriever.aclose()
    return {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "index_version": retriever.index.manifest.version,
        "summary": summarize(rows, k),
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=3, help="cutoff used for hit@k")
    parser.add_argument("--top-k", type=int, default=3, help="sections requested")
    parser.add_argument("--no-save", action="store_true")
    args = parser.parse_args()
    try:
        report = asyncio.run(run(args.k, args.top_k))
    except RuntimeError as exc:
        print(f"retrieval eval failed: {exc}", file=sys.stderr)
        return 1
    summary = report["summary"]
    print(
        f"hit@{args.k}={summary['hit_rate']:.1%} "
        f"({summary['hits']}/{summary['questions']})  mrr={summary['mrr']:.3f}"
    )
    for row in report["rows"]:
        mark = "-" if row["rank"] is None else f"rank {row['rank']}"
        print(f"{row['id']} {mark:8} {row['query']}")
    if not args.no_save:
        RESULTS.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = RESULTS / f"retrieval-{stamp}.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"saved {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
