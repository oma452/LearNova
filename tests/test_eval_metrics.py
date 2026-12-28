"""Multi-gold retrieval scoring: mirror passage counts, nDCG capped at 1."""

import importlib.util
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))

spec = importlib.util.spec_from_file_location(
    "run_retrieval", Path(__file__).resolve().parents[1] / "eval" / "run_retrieval.py"
)
run_retrieval = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_retrieval)
metrics = run_retrieval.metrics


def test_both_golds_retrieved_ndcg_not_above_one():
    m = metrics([True, True] + [False] * 8)
    assert m["recall@1"] == 1.0
    assert m["mrr@10"] == 1.0
    assert m["ndcg@10"] == 1.0


def test_best_ranked_gold_drives_mrr_and_ndcg():
    m = metrics([False, True, True] + [False] * 7)
    assert m["recall@1"] == 0.0
    assert m["recall@5"] == 1.0
    assert m["mrr@10"] == 0.5
    assert m["ndcg@10"] == 1 / math.log2(3)


def test_no_gold_scores_zero():
    m = metrics([False] * 10)
    assert all(v == 0.0 for v in m.values())
