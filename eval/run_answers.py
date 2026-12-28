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

from common import chunk_corpus, enforce_caps, estimate_cost, load_jsonl, make_backend, percentile

from src.Chatbot.retrieval import ABSTENTION_AR, ABSTENTION_EN, Chunk, detect_language, search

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
    """Pick the dense-score threshold maximising Youden J (recall - false-abstention rate).

    scored: (best_dense_score, answerable). Abstain when score < threshold.
    """
    best = {"threshold": 0.0, "f1": 0.0}
    for candidate in [i / 100 for i in range(0, 81, 2)]:
        tp = sum(1 for s, a in scored if s < candidate and not a)
        fp = sum(1 for s, a in scored if s < candidate and a)
        fn = sum(1 for s, a in scored if s >= candidate and not a)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        false_rate = fp / sum(1 for _, a in scored if a) if scored else 0.0
        f1 = recall - false_rate  # Youden J
        if f1 > best["f1"]:
            best = {
                "threshold": candidate,
                "f1": round(f1, 4),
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
):
    corpus = load_jsonl("corpus.jsonl")
    questions = load_jsonl("questions.jsonl")
    if limit_questions:
        questions = questions[:limit_questions]
    cost = enforce_caps(backend, len(questions), len(corpus), max_questions, max_cost_usd, yes)
    embed, generate, labels = make_backend(backend)
    rows = chunk_corpus(corpus, 700, 150)
    embeddings = embed([r["text"] for r in rows])
    chunks = [
        Chunk(r["chunk_id"], r["lesson_id"], r["lesson_title"], r["text"], r["page"], emb)
        for r, emb in zip(rows, embeddings, strict=True)
    ]
    gold_of = {r["chunk_id"]: r["gold_id"] for r in rows}
    q_embeddings = embed([q["question"] for q in questions])

    # First pass: calibrate abstention threshold on best dense scores.
    retrieved, scored = [], []
    for question, q_emb in zip(questions, q_embeddings, strict=True):
        ranked = search(question["question"], chunks, q_emb, mode=mode, limit=5)
        retrieved.append(ranked)
        scored.append((max((r.dense_score for r in ranked), default=0.0), question["answerable"]))
    calibration = calibrate_threshold(scored)
    if threshold is None:
        threshold = calibration["threshold"]
    print(f"Calibrated abstention threshold: {threshold} (F1={calibration['f1']})")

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
    for question, ranked in zip(questions, retrieved, strict=True):
        start = time.perf_counter()
        best = max((r.dense_score for r in ranked), default=0.0)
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
                "best_dense_score": round(best, 4),
                "answer": answer[:200],
            }
        )

    answered = stats["answerable"] - stats["false_abstentions"]
    summary = {
        "backend": backend,
        "models": labels,
        "date": str(date.today()),
        "mode": mode,
        "threshold": threshold,
        "calibration": calibration,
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
        "judge": "llm-rubric" if backend == "openai" else "token-overlap (extractive generation)",
    }
    out_dir = Path(__file__).parent / "results" / summary["date"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"answers-{backend}.json").write_text(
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
    args = parser.parse_args()
    run(
        args.backend,
        args.max_questions,
        args.max_cost_usd,
        args.yes,
        args.limit_questions,
        args.mode,
        args.threshold,
    )
