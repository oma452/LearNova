# Demo

`docker compose -f Docker/docker-compose.yml --profile demo up --build`
starts Postgres+pgvector, Redis, the API and a one-shot seed service
(`scripts/seed_demo.py`, idempotent). UI at http://localhost:8001/demo,
API docs at http://localhost:8001/docs.

Seeded accounts (password `demo1234`, log in by unique ID): student
`22001`, teacher `11001`, admin `ADMIN001` (emails student1@demo.learnova
etc. exist in the seed data but login takes the unique ID). Lessons are original passages from the eval corpus
(one Arabic). With `GENERATION_BACKEND=fake` and `EMBEDDING_BACKEND=fake`
(set `EMBEDDING_MODEL_SIZE=256`) no API key or spending is needed; with a
real key set both backends to `openai` and size 1536.

## GIF/screenshots (recorded 2026-12-28)

`docs/assets/demo.gif` plus `student-chat.png`, `teacher-upload.png` and
`analytics.png` are real captures of this demo flow (login -> cited
answer -> citation expanded -> abstention -> teacher upload -> analytics),
recorded headlessly against Postgres/pgvector with
`GENERATION_BACKEND=fake`, `EMBEDDING_BACKEND=local` (MiniLM) and the
cross-encoder abstention signal; Redis was an in-memory fake server for
that capture. No mock images; re-record the same way after UI changes.

## Live demo (owner step)

No hosting account was created. If deploying publicly: demo-only seeded
data, per-IP rate limit, cheap model with a daily spending cap, and never
real student data.
