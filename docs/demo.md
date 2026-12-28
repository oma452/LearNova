# Demo

`docker compose -f Docker/docker-compose.yml --profile demo up --build`
starts Postgres+pgvector, Redis, the API and a one-shot seed service
(`scripts/seed_demo.py`, idempotent). UI at http://localhost:8001/demo,
API docs at http://localhost:8001/docs.

Seeded accounts (password `demo1234`): admin@demo.learnova,
teacher1@demo.learnova, teacher2@demo.learnova, student1..5@demo.learnova,
parent@demo.learnova. Lessons are original passages from the eval corpus
(one Arabic). With `GENERATION_BACKEND=fake` and `EMBEDDING_BACKEND=fake`
(set `EMBEDDING_MODEL_SIZE=256`) no API key or spending is needed; with a
real key set both backends to `openai` and size 1536.

## Recording the GIF/screenshots (owner step)

Not recorded yet: the working VM had no Docker or browser, so no honest
screenshot could be taken. Record 30-60s: student asks a question -> cited
answer -> clicks a citation -> off-syllabus question -> abstention ->
roadmap request -> approve -> roadmap. Save as `docs/assets/demo.gif`
plus `docs/assets/student-chat.png`, `teacher-upload.png`, `analytics.png`,
then embed the GIF at the top of the README. Do not use mock images.

## Live demo (owner step)

No hosting account was created. If deploying publicly: demo-only seeded
data, per-IP rate limit, cheap model with a daily spending cap, and never
real student data.
