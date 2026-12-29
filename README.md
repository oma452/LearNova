# LearNova 🎓

AI-powered school platform whose tutor answers only from the student's own
teacher's lessons, with citations, abstention when the lessons do not cover
the question, and measured retrieval quality in English and Arabic.

[![CI](https://github.com/oma452/LearNova/actions/workflows/ci.yml/badge.svg)](https://github.com/oma452/LearNova/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-336791)
![License](https://img.shields.io/badge/license-Apache%202.0-green)

![LearNova demo: login, cited answer, abstention, teacher upload, analytics](docs/assets/demo.gif)

Real capture of the seeded demo (fake generation, local MiniLM
embeddings + cross-encoder abstention), recorded 2026-12-28 against
Postgres/pgvector with an in-memory fake Redis for that capture; no
mock images. Screenshots:
[student chat](docs/assets/student-chat.png),
[teacher upload](docs/assets/teacher-upload.png),
[analytics](docs/assets/analytics.png). Script: [docs/demo.md](docs/demo.md).


## What's interesting technically

- **Grounded tutor with citations:** every lesson answer returns
  `sources: [{lesson_id, lesson_title, chunk_id, page, snippet}]` and marks
  claims `[1]`, `[2]`; retrieval is restricted to the student's enrolled
  classrooms before ranking (cross-classroom access-control test in CI).
- **Abstention:** below a calibrated threshold on the cross-encoder
  relevance score the tutor says it could not find the answer in the
  student's lessons, in the question's language, instead of guessing.
  Without the optional reranker dependency it falls back to a calibrated
  dense-score threshold.
- **Hybrid retrieval:** pgvector dense + Postgres full-text (tsvector)
  fused with Reciprocal Rank Fusion (k=60), Arabic text normalisation,
  and a local multilingual cross-encoder that scores the candidate pool
  for abstention. Modes: `dense|bm25|hybrid|hybrid_rerank` (rerank
  ranking measured worse than hybrid, so hybrid stays the default).
- **Human-in-the-loop roadmap:** LangGraph interrupt with a persistent
  Postgres checkpointer; approve/deny resumes across separate requests.
- **Measured, honestly:** reproducible eval harness with hard cost caps;
  fake-backend smoke numbers are labelled as such, never as model quality.

## Evaluation

<!-- EVAL-TABLE-START -->
Measured 2026-12-28 with backend `local` (embedding `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, generation `fake-extractive`, reranker `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`).
**Free local run**: real multilingual embeddings on CPU, no API key and no cost; generation is still extractive, so answer numbers measure the pipeline, not an LLM. Reproduce with `pip install -r eval/requirements.txt` then `make eval-full BACKEND=local`.

| Chunking | Mode | Recall@1 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 | R@5 EN | R@5 AR |
|---|---|---|---|---|---|---|---|---|
| 700/150 | dense | 0.825 | 0.960 | 0.990 | 0.891 | 0.916 | 0.967 | 0.940 |
| 700/150 | bm25 | 0.895 | 0.975 | 0.980 | 0.931 | 0.944 | 0.967 | 1.000 |
| 700/150 | hybrid | 0.920 | 0.990 | 1.000 | 0.952 | 0.964 | 0.987 | 1.000 |
| 700/150 | hybrid_rerank | 0.865 | 0.960 | 0.985 | 0.903 | 0.923 | 0.953 | 0.980 |
| 400/80 | dense | 0.825 | 0.960 | 0.990 | 0.891 | 0.916 | 0.967 | 0.940 |
| 400/80 | bm25 | 0.895 | 0.975 | 0.980 | 0.931 | 0.944 | 0.967 | 1.000 |
| 400/80 | hybrid | 0.920 | 0.990 | 1.000 | 0.952 | 0.964 | 0.987 | 1.000 |
| 400/80 | hybrid_rerank | 0.865 | 0.960 | 0.985 | 0.903 | 0.923 | 0.953 | 0.980 |

Answers (hybrid, rerank signal, threshold 0.32): correctness 0.386 (correct / 179 answered answerable questions; falsely abstained questions are excluded from that denominator), citation precision 0.382 (supported citations / all citations emitted on answered answerable questions), abstention on unanswerable 0.833, false abstention 0.105, generation-step latency p50 0.04 ms / p95 0.06 ms (extractive generation only, excludes retrieval); cross-encoder abstention scoring of the top-20 pool p50 2105.56 ms / p95 2810.32 ms on the eval CPU, which dominates end-to-end latency, cost per 1,000 questions $0.0.

Honest notes: Hybrid (Recall@5 0.990) matches or beats BM25 (0.975) and dense (0.960) at 700/150 on this set, and both chunking settings score identically because passages are shorter than one chunk. Questions share vocabulary with gold passages, so scores are an upper bound, and all 230 questions were audited against the corpus on 2026-12-28 (13 fixed; the 14 flagged were adjudicated the same day, 7 fixed and 7 kept as trivially entailed; that audit is not an independent human review, and owner spot-check is still pending). Recall@k in the table is hit-rate@k (any gold chunk in the top k), not the fraction of all gold chunks retrieved. Mirrored EN/AR passages both count as gold, and the 30 unanswerable questions are on-topic near-misses; abstention uses the signal/threshold calibrated on this frozen set (see eval/README.md). Method and reproduction: [eval/README.md](eval/README.md).
<!-- EVAL-TABLE-END -->

## Architecture

```mermaid
flowchart TD
    A[src/Api/routers] --> B[src/Controllers]
    B --> C[src/Models/services]
    C --> D[src/Models/repositories]
    D --> E[(PostgreSQL + pgvector)]
    B --> F[LangGraph tutor]
    F --> G[MCP lesson retrieval]
    G --> E
```

```mermaid
flowchart TD
    CLS[Classify] -->|lesson question| QA[Retrieve, cite or abstain]
    CLS -->|roadmap| GATE[Approval gate: interrupt]
    CLS -->|irrelevant| IRR[Irrelevant handler]
    GATE -->|approved| RM[Roadmap generator]
    GATE -->|denied| IRR
    QA --> QR[Quality reflection]
    RM --> QR
    QR -->|enhance, max 2| ENH[Enhancement]
    ENH --> QR
    QR --> OUT[Format answer + sources]
    IRR --> OUT
```

Details: [docs/architecture.md](docs/architecture.md) ·
Decisions: [docs/decisions/](docs/decisions/)

**Stack:** FastAPI · SQLAlchemy 2 (async) · PostgreSQL + pgvector ·
Alembic · Redis · Celery + Flower · LangGraph · MCP · OpenAI (or fake
backend) · Docker Compose

**Roles:** students (cited RAG tutor, practice, roadmaps, exams,
analytics), teachers (PDF lesson upload, questions/exams, tracking),
parents (access-code registration, linked students), admins (terms,
subjects, classrooms, analytics).

## Quick Start

### Demo (seeded, fake backend works without an API key)

```bash
git clone https://github.com/oma452/LearNova.git
cd LearNova
cp .env.example .env.docker   # POSTGRES_HOST=db, REDIS_HOST=redis,
                              # GENERATION_BACKEND=fake, EMBEDDING_BACKEND=fake,
                              # EMBEDDING_MODEL_SIZE=256 for the free demo
docker compose -f Docker/docker-compose.yml --profile demo up --build
```

Open http://localhost:8001/demo, log in with unique ID `22001` /
`demo1234` (teacher `11001`, admin `ADMIN001`). Ask a lesson question for cited
sources, an off-syllabus question for abstention, or request a roadmap
and approve it. See [docs/demo.md](docs/demo.md).

### Local development

Requires Python 3.10+, PostgreSQL with pgvector, Redis.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r src/requirements.txt -r requirements-dev.txt
cp .env.example .env
cd Docker && docker compose up -d db redis && cd ..
alembic upgrade head
python scripts/create_admin.py
uvicorn src.main:app --reload   # http://localhost:8000/docs, /demo
```

Authentication is JWT access/refresh with email verification under
`/api/v1/auth/`; users get role-based IDs (students `22xxx`, teachers
`11xxx`, parents `P22xxx`, admins `ADMINxxx`). Students may
self-register; teacher and parent accounts must be provisioned by an
admin first (pending record + one-time claim code), so nobody can
self-register as a teacher or as another student's parent. See
[SECURITY.md](SECURITY.md).

## Testing

```bash
make lint    # ruff check + format
make test    # pytest, fake LLM/embedder, zero paid API calls
make eval-small
```

CI (`.github/workflows/ci.yml`) runs Python 3.10/3.12, ruff, pytest
with coverage, Alembic upgrade on pgvector+Redis services, and a
Docker build.

## Team and roles

Team project built with [ahmedwalid00](https://github.com/ahmedwalid00).
Omar Shibl was responsible for the AI core: the retrieval pipeline and the
LangGraph tutor. Most commits were pushed from one shared machine, so the
commit history does not show who wrote which part.

## Roadmap / Known Issues

- [x] Redis chatbot memory; persistent checkpointer for HITL approval
- [x] CORS/middleware; JWT expiry from settings; file-type validation
- [x] Citations, abstention, hybrid retrieval, Arabic support
- [x] Tests + CI workflow, evaluation harness, demo seed + UI, usage metrics
- [x] CI workflow active; demo GIF/screenshots recorded 2026-12-28
- [ ] Owner: spot-check eval audit adjudications (2026-12-28),
      move the v1.0.0 tag/release to the current main (the existing tag
      predates the merged upgrade), repo settings (paid OpenAI eval
      optional; free local-embeddings eval done 2026-12-28)
- [ ] Caching; background lesson upload; MCP server creation rework
- [ ] Student to teacher rating endpoint; `back_populates` in academic_term

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security: [SECURITY.md](SECURITY.md).

## License

Apache License 2.0, see [LICENSE](LICENSE). Eval data licensing notes:
[eval/data/SOURCES.md](eval/data/SOURCES.md).
