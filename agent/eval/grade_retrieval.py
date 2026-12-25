from typing import Any


def first_match_rank(sources: list[Any], expected_sections: list[str]) -> int | None:
    expected = set(expected_sections)
    for rank, source in enumerate(sources, start=1):
        section = source.section if hasattr(source, "section") else source.get("section")
        if section in expected:
            return rank
    return None


def summarize(rows: list[dict[str, Any]], k: int) -> dict[str, float | int]:
    total = len(rows)
    within = [
        row["rank"]
        for row in rows
        if row["rank"] is not None and row["rank"] <= k
    ]
    hits = len(within)
    reciprocal = sum(1.0 / rank for rank in within)
    return {
        "questions": total,
        "k": k,
        "hits": hits,
        "hit_rate": hits / total if total else 0.0,
        "mrr": reciprocal / total if total else 0.0,
    }
