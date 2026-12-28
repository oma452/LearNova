# LearNova 🎓

AI-powered educational platform for schools: personalized learning, dynamic assessments, and actionable analytics for students, teachers, parents, and admins.

[![CI](https://github.com/oma452/LearNova/actions/workflows/ci.yml/badge.svg)](https://github.com/oma452/LearNova/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/oma452/LearNova/branch/main/graph/badge.svg)](https://codecov.io/gh/oma452/LearNova)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-336791)
![License](https://img.shields.io/badge/license-Apache%202.0-green)

## At a glance

- **Deployment:** <!-- TODO(owner): confirm wording, e.g. "piloted at a school in Riyadh" -->
- **Team project:** built with [ahmedwalid00](https://github.com/ahmedwalid00). Omar Shibl was responsible for the AI core: the retrieval pipeline and the LangGraph tutor. Most commits were pushed from one shared machine, so the commit history does not show who wrote which part.

## How the tutor stays grounded in the teacher's lessons

1. **Ingest:** teachers upload lesson PDFs, which are chunked, embedded and stored in PostgreSQL with pgvector.
2. **Retrieve:** a student's question is answered from a similarity search over that teacher's lessons, so answers come from what was taught rather than the open web.
3. **Orchestrate:** a LangGraph workflow classifies each request, routes it to tools through an MCP server, keeps session memory, and asks for human approval before generating a personalised study roadmap.

## Features

| Role | What they get |
|------|---------------|
| **Students** | RAG chatbot over lessons (LangGraph agent + MCP), practice questions, personalized roadmaps, exams, weekly/term analytics |
| **Teachers** | PDF lesson upload (chunked + embedded into pgvector), question & exam creation, student performance tracking |
| **Parents** | Register via admin-issued access code and follow linked students |
| **Admins** | Academic terms/weeks, subjects, classrooms, role-based unique ID generation, analytics |

## Tech Stack

FastAPI · SQLAlchemy (async) · PostgreSQL + pgvector · Alembic · Redis · Celery + Flower · LangGraph / LangChain · MCP · OpenAI · Docker Compose

## Architecture

```
Router (src/Api/routers) → Controller (src/Controllers) → Service (src/Models/services) → Repository (src/Models/repositories) → DB
```

```
src/
├── Api/            # routers, schemas, dependencies, JWT utils
├── Chatbot/        # LangGraph agent (nodes, state, prompts), MCP servers, chat sessions
├── Controllers/    # orchestration between routes and services
├── Models/         # DB schemes, Alembic migrations, services, repositories
├── Stores/         # LLM + VectorDB provider abstractions (factory pattern)
├── Tasks/          # Celery tasks (email, maintenance)
├── Helpers/        # settings / config
└── utils/          # PDF processing, embeddings, file validation
Docker/             # Dockerfile, docker-compose.yml, pgvector init SQL
scripts/            # e.g. create_admin.py
```

## Quick Start

### Demo (seeded, fake backend works without an API key)

```bash
git clone https://github.com/oma452/LearNova.git
cd LearNova
cp .env.example .env.docker   # set POSTGRES_HOST=db, REDIS_HOST=redis,
                              # GENERATION_BACKEND=fake, EMBEDDING_BACKEND=fake,
                              # EMBEDDING_MODEL_SIZE=256 for the free demo
docker compose -f Docker/docker-compose.yml --profile demo up --build
```

Then open http://localhost:8001/demo and log in as
`student1@demo.learnova` / `demo1234` (also teacher1@ and admin@).
Ask a lesson question to see cited sources, ask something off-syllabus to
see abstention, or request a roadmap and approve it.

### Option A: Docker Compose (full stack)

```bash
git clone https://github.com/oma452/LearNova.git
cd LearNova
cp .env.example .env.docker      # fill in values (POSTGRES_HOST=db, REDIS_HOST=redis)
cd Docker && docker compose up -d --build
```

- API: http://localhost:8001 (docs at `/docs`)
- Flower (Celery): http://localhost:5555

### Option B: Local development

Requires Python 3.10+, PostgreSQL with pgvector, and Redis.

```bash
git clone https://github.com/oma452/LearNova.git
cd LearNova
python -m venv .venv && source .venv/bin/activate
pip install -r src/requirements.txt
cp .env.example .env             # fill in values

cd Docker && docker compose up -d db redis && cd ..   # DB + Redis only
alembic upgrade head                                   # create tables
python scripts/create_admin.py                         # create first admin

uvicorn src.main:app --reload                          # http://localhost:8000/docs
celery -A src.celery_app worker --loglevel=info --queues=default,email_queue
```

## Authentication

JWT access/refresh tokens, email verification, and password reset.
Endpoints live under `/api/v1/auth/`: `sign-up`, `login`, `logout`, `verify-email`, `request-password-reset`, `confirm-password-reset`, `refresh_token`.

Users get human-readable role-based IDs (students `22xxx`, teachers `11xxx`, parents `P22xxx`, admins `ADMINxxx`).

## Evaluation

<!-- EVAL-TABLE-START -->
Measured 2026-12-28 with backend `fake` (embedding `fake-hashed-bow`, generation `fake-extractive`).
**Fake-backend smoke numbers**: hashed bag-of-words embedder and extractive generation. They verify the pipeline end to end; they are not model quality. The paid OpenAI run is an owner step (see `eval/README.md`).

| Chunking | Mode | Recall@1 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 | R@5 EN | R@5 AR |
|---|---|---|---|---|---|---|---|---|
| 700/150 | dense | 0.545 | 0.825 | 0.920 | 0.667 | 0.728 | 0.820 | 0.840 |
| 700/150 | bm25 | 0.895 | 0.960 | 0.965 | 0.924 | 0.935 | 0.967 | 0.940 |
| 700/150 | hybrid | 0.755 | 0.915 | 0.965 | 0.827 | 0.860 | 0.920 | 0.900 |
| 700/150 | hybrid_rerank | 0.755 | 0.915 | 0.965 | 0.827 | 0.860 | 0.920 | 0.900 |
| 400/80 | dense | 0.545 | 0.825 | 0.920 | 0.667 | 0.728 | 0.820 | 0.840 |
| 400/80 | bm25 | 0.895 | 0.960 | 0.965 | 0.924 | 0.935 | 0.967 | 0.940 |
| 400/80 | hybrid | 0.755 | 0.915 | 0.965 | 0.827 | 0.860 | 0.920 | 0.900 |
| 400/80 | hybrid_rerank | 0.755 | 0.915 | 0.965 | 0.827 | 0.860 | 0.920 | 0.900 |

Answers (hybrid, threshold 0.14): correctness 0.306, citation precision 0.538, abstention on unanswerable 0.233, false abstention 0.135, latency p50 0.02 ms / p95 0.04 ms, cost per 1,000 questions $0.0.

Honest notes: BM25 beats dense and hybrid with the fake embedder (expected - hashed bag-of-words is lexical), and both chunking settings score identically because passages are shorter than one chunk. Questions share vocabulary with gold passages, so scores are an upper bound. Method and reproduction: [eval/README.md](eval/README.md).
<!-- EVAL-TABLE-END -->

## Roadmap / Known Issues

- [ ] Use Redis for the chatbot memory saver
- [ ] Add caching; move chatbot and lesson upload to background tasks
- [ ] Better file-extension/type validation
- [ ] Rework MCP server creation logic
- [ ] Add CORS and middleware
- [ ] Fix human-in-the-loop approval endpoint
- [ ] Fix student → teacher rating endpoint
- [ ] Fix `back_populates` in the `academic_term` model
- [ ] JWT expiry mismatch (handler uses 60 min, env documents 30 min)

## Contributing

1. Fork and create a branch: `git checkout -b feat/my-feature`
2. Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `chore:`)
3. Open a pull request against `main`

## License

Apache License 2.0, see [LICENSE](LICENSE).
