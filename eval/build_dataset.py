"""Build eval/data/corpus.jsonl and questions.jsonl from corpus_data.py.

Deterministic: rerunning produces byte-identical files. Questions were
written alongside the passages and audited against the corpus on
2026-12-28; owner spot-check of flagged items is still pending
(see eval/README.md).
"""

import json
from pathlib import Path

from corpus_data import ARABIC, ENGLISH, UNANSWERABLE_AR, UNANSWERABLE_EN  # noqa: F401

DATA = Path(__file__).parent / "data"


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    corpus, questions = [], []
    for lang, entries in (("en", ENGLISH), ("ar", ARABIC)):
        for i, (title, passage, qa) in enumerate(entries, 1):
            chunk_id = f"{lang}-{i:02d}"
            corpus.append(
                {
                    "chunk_id": chunk_id,
                    "lesson_id": f"lesson-{chunk_id}",
                    "lesson_title": title,
                    "language": lang,
                    "page": 1,
                    "text": passage,
                }
            )
            # ar-01..ar-10 mirror en-01..en-10 topic for topic, so the
            # cross-language equivalent passage also contains the answer
            # and counts as a second gold chunk.
            gold = [chunk_id]
            if i <= len(ARABIC):
                gold.append(f"{'ar' if lang == 'en' else 'en'}-{i:02d}")
            for j, (question, reference) in enumerate(qa, 1):
                questions.append(
                    {
                        "id": f"{chunk_id}-q{j}",
                        "language": lang,
                        "question": question,
                        "gold_chunk_ids": gold,
                        "reference_answer": reference,
                        "answerable": True,
                    }
                )
    for i, question in enumerate(UNANSWERABLE_EN, 1):
        questions.append(
            {
                "id": f"unans-en-{i:02d}",
                "language": "en",
                "question": question,
                "gold_chunk_ids": [],
                "reference_answer": "",
                "answerable": False,
            }
        )
    for i, question in enumerate(UNANSWERABLE_AR, 1):
        questions.append(
            {
                "id": f"unans-ar-{i:02d}",
                "language": "ar",
                "question": question,
                "gold_chunk_ids": [],
                "reference_answer": "",
                "answerable": False,
            }
        )
    for name, rows in (("corpus.jsonl", corpus), ("questions.jsonl", questions)):
        with open(DATA / name, "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"corpus chunks: {len(corpus)}  questions: {len(questions)}")
    print(
        "answerable en:",
        sum(1 for q in questions if q["answerable"] and q["language"] == "en"),
        "ar:",
        sum(1 for q in questions if q["answerable"] and q["language"] == "ar"),
        "unanswerable:",
        sum(1 for q in questions if not q["answerable"]),
    )


if __name__ == "__main__":
    main()
