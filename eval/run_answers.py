"""Answer evaluation: citation precision, correctness, abstention, latency.

With --backend fake, generation is extractive and judging is token-overlap
against the reference: these are pipeline smoke numbers, not model quality.
With --backend openai, an LLM judge with a fixed rubric is used and the
hard cost caps in common.enforce_caps apply.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date
from pathlib import Path

from common import (
    chunk_corpus,
    enforce_caps,
    estimate_cost,
    load_jsonl,
    make_backend,
    make_reranker,
    percentile,
    stratified_sample,
)

from src.Chatbot.retrieval import (
    ABSTENTION_AR,
    ABSTENTION_EN,
    Chunk,
    abstention_signal,
    detect_language,
    search,
)

JUDGE_PROMPT = """You are grading a student's answer against a reference.
Reply with only YES or NO: does the answer contain the reference fact?
Reference: {reference}
Answer: {answer}"""


def overlap_correct(answer: str, reference: str) -> bool:
    from src.Chatbot.retrieval import tokenize

    ref = set(tokenize(reference))
    if not ref:
        return False
    return len(ref & set(tokenize(answer))) / len(ref) >= 0.5


def calibrate_threshold(scored: list[tuple[float, bool]]) -> dict:
    """Pick the score threshold maximising Youden J (recall - false-abstention rate).

    scored: (best_signal_score, answerable). Abstain when score < threshold.
    Same 0.01 grid for every signal so the comparison is fair.
    """
    n_answerable = sum(1 for _, a in scored if a)
    n_unanswerable = len(scored) - n_answerable
    if not n_answerable or not n_unanswerable:
        # Degenerate set: Youden J is undefined. Report the skip instead
        # of crashing (zero answerable) or inventing a threshold.
        return {
            "threshold": None,
            "youden_j": None,
            "skipped": "calibration needs both answerable and unanswerable questions",
            "n_answerable": n_answerable,
            "n_unanswerable": n_unanswerable,
        }
    best = {"threshold": 0.0, "youden_j": -1.0}
    for candidate in [i / 100 for i in range(0, 101)]:
        tp = sum(1 for s, a in scored if s < candidate and not a)
        fp = sum(1 for s, a in scored if s < candidate and a)
        fn = sum(1 for s, a in scored if s >= candidate and not a)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        false_rate = fp / n_answerable
        youden_j = recall - false_rate
        if youden_j > best["youden_j"]:
            best = {
                "threshold": candidate,
                "youden_j": round(youden_j, 4),
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "false_abstention_rate": round(false_rate, 4),
            }
    return best


def run(
    backend="fake",
    max_questions=250,
    max_cost_usd=1.0,
    yes=False,
    limit_questions=None,
    mode="hybrid",
    threshold=None,
    suffix="",
):
    corpus = load_jsonl("corpus.jsonl")
    questions = load_jsonl("questions.jsonl")
    if limit_questions:
        questions = stratified_sample(questions, limit_questions)
    cost = enforce_caps(backend, len(questions), len(corpus), max_questions, max_cost_usd, yes)
    embed, generate, labels = make_backend(backend)
    reranker = make_reranker(backend)
    labels = {**labels, "reranker": reranker.model_id if reranker else None}
    rows = chunk_corpus(corpus, 700, 150)
    embeddings = embed([r["text"] for r in rows])
    chunks = [
        Chunk(r["chunk_id"], r["lesson_id"], r["lesson_title"], r["text"], r["page"], emb)
        for r, emb in zip(rows, embeddings, strict=True)
    ]
    gold_of = {r["chunk_id"]: r["gold_id"] for r in rows}
    q_embeddings = embed([q["question"] for q in questions])

    # First pass: hybrid candidate pool (top 20). The cross-encoder
    # scores the pool for the abstention signal but does not reorder the
    # answer context: measured hybrid_rerank ranking is worse than
    # hybrid on this set (see run_retrieval), while its top score is the
    # stronger abstention signal. Signals compared on the same pool:
    # dense, rerank, combined.
    retrieved, pools = [], []
    signal_scores = {"dense": [], "rerank": [], "combined": []}
    rerank_latencies = []
    for question, q_emb in zip(questions, q_embeddings, strict=True):
        pool = search(question["question"], chunks, q_emb, mode=mode, limit=20)
        if reranker is not None:
            start = time.perf_counter()
            reranker(question["question"], pool)
            rerank_latencies.append((time.perf_counter() - start) * 1000)
        pools.append(pool)
        retrieved.append(pool[:5])
        for signal in signal_scores:
            signal_scores[signal].append((abstention_signal(pool, signal), question["answerable"]))
    # Without a reranker there is no rerank/combined signal to compare;
    # reporting the dense numbers under those names would be misleading.
    available = signal_scores if reranker is not None else {"dense": signal_scores["dense"]}
    signal_comparison = {
        signal: calibrate_threshold(scored) for signal, scored in available.items()
    }

    def _youden(cal: dict) -> float:
        # Older results files called this "f1"; accept both when reading.
        value = cal.get("youden_j", cal.get("f1"))
        return value if value is not None else -1.0

    if reranker is None:
        chosen_signal = "dense"
    else:
        chosen_signal = max(signal_comparison, key=lambda sig: _youden(signal_comparison[sig]))
    calibration = signal_comparison[chosen_signal]
    if threshold is None:
        # Calibration skipped (degenerate sample): fall back to the
        # configured defaults instead of a meaningless swept threshold.
        threshold = calibration["threshold"]
        if threshold is None:
            threshold = 0.32 if chosen_signal == "rerank" else 0.5
    for signal, cal in signal_comparison.items():
        print(
            f"Signal {signal}: threshold {cal['threshold']} YoudenJ {cal.get('youden_j')} "
            f"abstention {cal.get('recall')} false-abstention {cal.get('false_abstention_rate')}"
        )
    print(f"Chosen abstention signal: {chosen_signal} threshold {threshold}")

    stats = {
        "answerable": 0,
        "correct": 0,
        "citations": 0,
        "citations_supported": 0,
        "unanswerable": 0,
        "abstained_unanswerable": 0,
        "false_abstentions": 0,
    }
    latencies, records = [], []
    for question, ranked, pool in zip(questions, retrieved, pools, strict=True):
        start = time.perf_counter()
        best = abstention_signal(pool, chosen_signal)
        abstain = not ranked or best < threshold
        if abstain:
            answer = (
                ABSTENTION_AR if detect_language(question["question"]) == "ar" else ABSTENTION_EN
            )
            cited = []
        else:
            context = "\n".join(f"[{i}] {r.chunk.text}" for i, r in enumerate(ranked, 1))
            prompt = (
                "Answer only from the numbered lesson content. Cite claims like [1].\n"
                f"Question: {question['question']}\nContent:\n{context}"
            )
            answer = generate(prompt)
            cited = [int(n) for n in re.findall(r"\[(\d+)\]", answer)]
        latencies.append((time.perf_counter() - start) * 1000)

        if question["answerable"]:
            stats["answerable"] += 1
            if abstain:
                stats["false_abstentions"] += 1
            else:
                if backend == "openai":
                    verdict = generate(
                        JUDGE_PROMPT.format(reference=question["reference_answer"], answer=answer)
                    )
                    correct = verdict.strip().upper().startswith("YES")
                else:
                    correct = overlap_correct(answer, question["reference_answer"])
                stats["correct"] += int(correct)
                for n in cited:
                    if 1 <= n <= len(ranked):
                        stats["citations"] += 1
                        gold = gold_of[ranked[n - 1].chunk.chunk_id]
                        stats["citations_supported"] += int(gold in question["gold_chunk_ids"])
        else:
            stats["unanswerable"] += 1
            stats["abstained_unanswerable"] += int(abstain)
        records.append(
            {
                "id": question["id"],
                "abstained": abstain,
                "best_signal_score": round(best, 4),
                "best_dense_score": round(abstention_signal(pool, "dense"), 4),
                "best_rerank_score": (
                    round(max(r.rerank_score for r in pool if r.rerank_score is not None), 4)
                    if any(r.rerank_score is not None for r in pool)
                    else None
                ),
                "answer": answer[:200],
                # Cited chunks with provenance, so citation precision can
                # be audited from the results file alone.
                "citations": [
                    {
                        "marker": n,
                        "chunk_id": ranked[n - 1].chunk.chunk_id,
                        "lesson_title": ranked[n - 1].chunk.lesson_title,
                        "page": ranked[n - 1].chunk.page,
                        "gold": gold_of[ranked[n - 1].chunk.chunk_id] in question["gold_chunk_ids"],
                    }
                    for n in cited
                    if 1 <= n <= len(ranked)
                ],
            }
        )

    answered = stats["answerable"] - stats["false_abstentions"]
    summary = {
        "backend": backend,
        "models": labels,
        "date": str(date.today()),
        "mode": mode,
        "abstention_signal": chosen_signal,
        "threshold": threshold,
        "calibration": calibration,
        "signal_comparison": signal_comparison,
        "rerank_latency_p50_ms": round(percentile(rerank_latencies, 50), 2)
        if rerank_latencies
        else None,
        "rerank_latency_p95_ms": round(percentile(rerank_latencies, 95), 2)
        if rerank_latencies
        else None,
        "answer_correctness": round(stats["correct"] / answered, 4) if answered else 0.0,
        "citation_precision": round(stats["citations_supported"] / stats["citations"], 4)
        if stats["citations"]
        else 0.0,
        "abstention_rate_unanswerable": round(
            stats["abstained_unanswerable"] / stats["unanswerable"], 4
        )
        if stats["unanswerable"]
        else 0.0,
        "false_abstention_rate": round(stats["false_abstentions"] / stats["answerable"], 4)
        if stats["answerable"]
        else 0.0,
        "latency_p50_ms": round(percentile(latencies, 50), 2),
        "latency_p95_ms": round(percentile(latencies, 95), 2),
        "estimated_cost_usd": round(cost, 4),
        "cost_per_1000_questions_usd": round(estimate_cost(backend, 1000, len(corpus)), 4),
        "counts": stats,
        "n_questions": len(questions),
        "answered_answerable": answered,
        "judge": "llm-rubric" if backend == "openai" else "token-overlap (extractive generation)",
    }
    out_dir = Path(__file__).parent / "results" / summary["date"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"answers-{backend}{suffix}.json").write_text(
        json.dumps({"summary": summary, "records": records}, indent=2, ensure_ascii=False)
    )
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default="fake", choices=["fake", "local", "openai"])
    parser.add_argument("--max-questions", type=int, default=250)
    parser.add_argument("--max-cost-usd", type=float, default=1.0)
    parser.add_argument("--limit-questions", type=int, default=None)
    parser.add_argument("--mode", default="hybrid")
    parser.add_argument("--threshold", type=float, default=None)
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--suffix", default="", help="output filename suffix, e.g. -small")
    args = parser.parse_args()
    run(
        args.backend,
        args.max_questions,
        args.max_cost_usd,
        args.yes,
        args.limit_questions,
        args.mode,
        args.threshold,
        args.suffix,
    )
