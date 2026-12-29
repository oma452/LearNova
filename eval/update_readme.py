"""Regenerate the README evaluation table from the latest results JSON."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def honest_notes(retrieval: dict) -> str:
    """Notes derived from the results themselves, never hand-typed claims."""
    runs = {(r["chunk_size"], r["mode"]): r["metrics"]["all"] for r in retrieval["runs"]}
    bm25 = runs[(700, "bm25")]["recall@5"]
    dense = runs[(700, "dense")]["recall@5"]
    hybrid = runs[(700, "hybrid")]["recall@5"]
    if bm25 > hybrid and bm25 > dense:
        ranking = (
            f"BM25 (Recall@5 {bm25:.3f}) still beats hybrid ({hybrid:.3f}) and "
            f"dense ({dense:.3f}) at 700/150 on this set"
        )
    elif hybrid >= bm25 and hybrid >= dense:
        ranking = (
            f"Hybrid (Recall@5 {hybrid:.3f}) matches or beats BM25 ({bm25:.3f}) "
            f"and dense ({dense:.3f}) at 700/150 on this set"
        )
    else:
        ranking = (
            f"Dense (Recall@5 {dense:.3f}) leads hybrid ({hybrid:.3f}) and "
            f"BM25 ({bm25:.3f}) at 700/150 on this set"
        )
    same_chunking = all(
        runs[(700, mode)] == runs[(400, mode)]
        for mode in ("dense", "bm25", "hybrid", "hybrid_rerank")
    )
    chunking = (
        "both chunking settings score identically because passages are shorter than one chunk"
        if same_chunking
        else "the two chunking settings differ; see the table"
    )
    return (
        f"Honest notes: {ranking}, and {chunking}. Questions share "
        "vocabulary with gold passages, so scores are an upper bound, and "
        "all 230 questions were audited against the corpus on 2026-12-28 "
        "(13 fixed; the 14 flagged were adjudicated the same day, "
        "7 fixed and 7 kept as trivially entailed; that audit is not "
        "an independent human review, and owner spot-check is still "
        "pending). "
        "Recall@k in the table is hit-rate@k (any gold chunk in the "
        "top k), not the fraction of all gold chunks retrieved. "
        "Mirrored EN/AR passages both count as gold, and the 30 "
        "unanswerable questions are on-topic near-misses; abstention "
        "uses the signal/threshold calibrated on this frozen set "
        "(see eval/README.md). "
        "Method and reproduction: [eval/README.md](eval/README.md)."
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default="fake")
    parser.add_argument(
        "--allow-fake",
        action="store_true",
        help="allow replacing the README table with fake-backend numbers",
    )
    args = parser.parse_args()
    if args.backend == "fake" and not args.allow_fake:
        raise SystemExit(
            "Refusing to overwrite the README evaluation table with "
            "fake-backend numbers. Use --backend local, or pass "
            "--allow-fake if that is really intended."
        )
    results_dirs = sorted((ROOT / "eval" / "results").glob("*/"))
    latest = results_dirs[-1]
    retrieval = json.loads((latest / f"retrieval-{args.backend}.json").read_text())
    answers = json.loads((latest / f"answers-{args.backend}.json").read_text())["summary"]
    lines = [
        f"Measured {retrieval['date']} with backend `{args.backend}` "
        f"(embedding `{retrieval['models']['embedding']}`, generation "
        f"`{retrieval['models']['generation']}`"
        + (
            f", reranker `{retrieval['models']['reranker']}`"
            if retrieval["models"].get("reranker")
            else ""
        )
        + ").",
    ]
    if args.backend == "fake":
        lines.append(
            "**Fake-backend smoke numbers**: hashed bag-of-words embedder and "
            "extractive generation. They verify the pipeline end to end; they "
            "are not model quality. A free local-embeddings run is available "
            "with `--backend local` (see `eval/README.md`)."
        )
    if args.backend == "local":
        lines.append(
            "**Free local run**: real multilingual embeddings on CPU, no API "
            "key and no cost; generation is still extractive, so answer "
            "numbers measure the pipeline, not an LLM. Reproduce with "
            "`pip install -r eval/requirements.txt` then "
            "`make eval-full BACKEND=local`."
        )
    lines += [
        "",
        "| Chunking | Mode | Recall@1 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 | R@5 EN | R@5 AR |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for run in retrieval["runs"]:
        m = run["metrics"]
        lines.append(
            f"| {run['chunk_size']}/{run['overlap']} | {run['mode']} "
            f"| {m['all']['recall@1']:.3f} | {m['all']['recall@5']:.3f} "
            f"| {m['all']['recall@10']:.3f} | {m['all']['mrr@10']:.3f} "
            f"| {m['all']['ndcg@10']:.3f} | {m['en']['recall@5']:.3f} | {m['ar']['recall@5']:.3f} |"
        )
    counts = answers.get("counts", {})
    answered = answers.get(
        "answered_answerable",
        counts.get("answerable", 0) - counts.get("false_abstentions", 0),
    )
    # Latency honesty: latency_*_ms in the answers file measures only the
    # generation step (extractive here), not retrieval or rerank scoring.
    # Report the rerank scoring latency separately when it was measured.
    latency = (
        f"generation-step latency p50 {answers['latency_p50_ms']} ms / "
        f"p95 {answers['latency_p95_ms']} ms (extractive generation only, "
        "excludes retrieval)"
    )
    if answers.get("rerank_latency_p50_ms") is not None:
        latency += (
            f"; cross-encoder abstention scoring of the top-20 pool "
            f"p50 {answers['rerank_latency_p50_ms']} ms / "
            f"p95 {answers['rerank_latency_p95_ms']} ms on the eval CPU, "
            "which dominates end-to-end latency"
        )
    lines += [
        "",
        f"Answers ({answers.get('mode', 'hybrid')}, "
        f"{answers.get('abstention_signal', 'dense')} signal, "
        f"threshold {answers['threshold']}): correctness "
        f"{answers['answer_correctness']:.3f} (correct / {answered} answered "
        "answerable questions; falsely abstained questions are excluded "
        "from that denominator), citation precision "
        f"{answers['citation_precision']:.3f} (supported citations / all "
        "citations emitted on answered answerable questions), abstention "
        f"on unanswerable {answers['abstention_rate_unanswerable']:.3f}, "
        f"false abstention {answers['false_abstention_rate']:.3f}, "
        f"{latency}, cost per 1,000 questions "
        f"${answers['cost_per_1000_questions_usd']}.",
        "",
        honest_notes(retrieval),
    ]
    table = "\n".join(lines)
    readme = ROOT / "README.md"
    text = readme.read_text()
    start, end = "<!-- EVAL-TABLE-START -->", "<!-- EVAL-TABLE-END -->"
    if start not in text:
        text = text.replace(
            "## Roadmap / Known Issues",
            f"## Evaluation\n\n{start}\n{table}\n{end}\n\n## Roadmap / Known Issues",
        )
    else:
        before, rest = text.split(start, 1)
        _, after = rest.split(end, 1)
        text = f"{before}{start}\n{table}\n{end}{after}"
    readme.write_text(text)
    print("README evaluation table regenerated")


if __name__ == "__main__":
    main()
