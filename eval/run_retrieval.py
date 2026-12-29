"""Retrieval evaluation: Recall@k, MRR@10, nDCG@10 by mode and language.

Usage:
  python eval/run_retrieval.py --backend fake
  python eval/run_retrieval.py --backend openai --max-questions 230 --yes
"""

from __future__ import annotations

import argparse
import json
import math
import time
from datetime import date
from pathlib import Path

from common import (
    chunk_corpus,
    enforce_caps,
    load_jsonl,
    make_backend,
    make_reranker,
    stratified_sample,
)

from src.Chatbot.retrieval import Chunk, search


def metrics(ranked_gold: list[bool]) -> dict:
    """Multi-gold scoring: a hit is any gold chunk (incl. the mirrored
    cross-language passage); MRR/nDCG use the best-ranked gold only, so
    retrieving both golds cannot push nDCG above 1."""
    out = {}
    for k in (1, 5, 10):
        out[f"recall@{k}"] = 1.0 if any(ranked_gold[:k]) else 0.0
    best = next((i for i, hit in enumerate(ranked_gold[:10]) if hit), None)
    out["mrr@10"] = 1 / (best + 1) if best is not None else 0.0
    out["ndcg@10"] = 1 / math.log2(best + 2) if best is not None else 0.0
    return out


def run(
    backend="fake", max_questions=250, max_cost_usd=1.0, yes=False, limit_questions=None, suffix=""
):
    corpus = load_jsonl("corpus.jsonl")
    questions = [q for q in load_jsonl("questions.jsonl") if q["answerable"]]
    if limit_questions:
        questions = stratified_sample(questions, limit_questions)
    enforce_caps(backend, len(questions), len(corpus), max_questions, max_cost_usd, yes)
    embed, _generate, labels = make_backend(backend)
    reranker = make_reranker(backend)
    labels = {**labels, "reranker": reranker.model_id if reranker else None}

    results = {
        "backend": backend,
        "models": labels,
        "date": str(date.today()),
        "n_questions": len(questions),
        "n_by_language": {
            lang: sum(1 for q in questions if q["language"] == lang) for lang in ("en", "ar")
        },
        # recall@k here is hit-rate@k: 1 if any gold chunk is in the top
        # k, averaged over questions. It is not the fraction of all gold
        # chunks retrieved.
        "recall_definition": "hit-rate@k (any gold in top k)",
        "runs": [],
    }
    for chunk_size, overlap in ((700, 150), (400, 80)):
        rows = chunk_corpus(corpus, chunk_size, overlap)
        embeddings = embed([r["text"] for r in rows])
        chunks = [
            Chunk(r["chunk_id"], r["lesson_id"], r["lesson_title"], r["text"], r["page"], emb)
            for r, emb in zip(rows, embeddings, strict=True)
        ]
        gold_of = {r["chunk_id"]: r["gold_id"] for r in rows}
        q_embeddings = embed([q["question"] for q in questions])
        for mode in ("dense", "bm25", "hybrid", "hybrid_rerank"):
            per_lang: dict[str, list[dict]] = {"en": [], "ar": [], "all": []}
            start = time.perf_counter()
            for question, q_emb in zip(questions, q_embeddings, strict=True):
                ranked = search(
                    question["question"], chunks, q_emb, mode=mode, limit=10, reranker=reranker
                )
                hits = [gold_of[r.chunk.chunk_id] in question["gold_chunk_ids"] for r in ranked]
                m = metrics(hits)
                per_lang[question["language"]].append(m)
                per_lang["all"].append(m)
            elapsed = time.perf_counter() - start
            summary = {
                lang: {
                    key: round(sum(m[key] for m in ms) / len(ms), 4) if ms else 0.0
                    for key in ("recall@1", "recall@5", "recall@10", "mrr@10", "ndcg@10")
                }
                for lang, ms in per_lang.items()
            }
            results["runs"].append(
                {
                    "chunk_size": chunk_size,
                    "overlap": overlap,
                    "mode": mode,
                    "n_chunks": len(chunks),
                    "latency_ms_per_question": round(elapsed / len(questions) * 1000, 2),
                    "metrics": summary,
                }
            )
            print(
                f"chunk={chunk_size}/{overlap} mode={mode:14s} "
                f"R@5 all={summary['all']['recall@5']:.3f} en={summary['en']['recall@5']:.3f} "
                f"ar={summary['ar']['recall@5']:.3f} MRR={summary['all']['mrr@10']:.3f}"
            )
    out_dir = Path(__file__).parent / "results" / results["date"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"retrieval-{backend}{suffix}.json").write_text(json.dumps(results, indent=2))
    table = render_table(results)
    (out_dir / f"retrieval-{backend}{suffix}.md").write_text(table)
    print(f"\nWrote {out_dir}/retrieval-{backend}{suffix}.json and .md")
    return results


def render_table(results: dict) -> str:
    lines = [
        f"Retrieval results ({results['date']}, backend={results['backend']}, "
        f"embedding={results['models']['embedding']})",
        "",
        "| Chunking | Mode | Recall@1 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 | R@5 EN | R@5 AR |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for run_ in results["runs"]:
        m = run_["metrics"]
        lines.append(
            f"| {run_['chunk_size']}/{run_['overlap']} | {run_['mode']} "
            f"| {m['all']['recall@1']:.3f} | {m['all']['recall@5']:.3f} "
            f"| {m['all']['recall@10']:.3f} | {m['all']['mrr@10']:.3f} "
            f"| {m['all']['ndcg@10']:.3f} | {m['en']['recall@5']:.3f} | {m['ar']['recall@5']:.3f} |"
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default="fake", choices=["fake", "local", "openai"])
    parser.add_argument("--max-questions", type=int, default=250)
    parser.add_argument("--max-cost-usd", type=float, default=1.0)
    parser.add_argument("--limit-questions", type=int, default=None)
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--suffix", default="", help="output filename suffix, e.g. -small")
    args = parser.parse_args()
    run(
        args.backend,
        args.max_questions,
        args.max_cost_usd,
        args.yes,
        args.limit_questions,
        args.suffix,
    )
