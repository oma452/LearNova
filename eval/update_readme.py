"""Regenerate the README evaluation table from the latest results JSON."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default="fake")
    args = parser.parse_args()
    results_dirs = sorted((ROOT / "eval" / "results").glob("*/"))
    latest = results_dirs[-1]
    retrieval = json.loads((latest / f"retrieval-{args.backend}.json").read_text())
    answers = json.loads((latest / f"answers-{args.backend}.json").read_text())["summary"]
    lines = [
        f"Measured {retrieval['date']} with backend `{args.backend}` "
        f"(embedding `{retrieval['models']['embedding']}`, generation "
        f"`{retrieval['models']['generation']}`).",
    ]
    if args.backend == "fake":
        lines.append(
            "**Fake-backend smoke numbers**: hashed bag-of-words embedder and "
            "extractive generation. They verify the pipeline end to end; they "
            "are not model quality. The paid OpenAI run is an owner step "
            "(see `eval/README.md`)."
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
    lines += [
        "",
        f"Answers (hybrid, threshold {answers['threshold']}): correctness "
        f"{answers['answer_correctness']:.3f}, citation precision "
        f"{answers['citation_precision']:.3f}, abstention on unanswerable "
        f"{answers['abstention_rate_unanswerable']:.3f}, false abstention "
        f"{answers['false_abstention_rate']:.3f}, latency p50 "
        f"{answers['latency_p50_ms']} ms / p95 {answers['latency_p95_ms']} ms, "
        f"cost per 1,000 questions ${answers['cost_per_1000_questions_usd']}.",
        "",
        "Honest notes: BM25 beats dense and hybrid with the fake embedder "
        "(expected - hashed bag-of-words is lexical), and both chunking "
        "settings score identically because passages are shorter than one "
        "chunk. Questions share vocabulary with gold passages, so scores are "
        "an upper bound. Method and reproduction: [eval/README.md](eval/README.md).",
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
