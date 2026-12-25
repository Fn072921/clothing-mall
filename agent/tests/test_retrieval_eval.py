from eval.grade_retrieval import first_match_rank, summarize


class Source:
    def __init__(self, section):
        self.section = section


def test_first_match_rank_uses_section_names():
    sources = [Source("无关"), Source("清洗"), Source("送礼")]

    assert first_match_rank(sources, ["送礼", "清洗"]) == 2
    assert first_match_rank(sources, ["洗标"]) is None


def test_summary_counts_hits_within_cutoff_and_mrr():
    rows = [
        {"rank": 1},
        {"rank": 3},
        {"rank": None},
        {"rank": 2},
    ]

    summary = summarize(rows, k=2)

    assert summary["hits"] == 2
    assert summary["hit_rate"] == 0.5
    assert summary["mrr"] == (1 + 1 / 2) / 4
