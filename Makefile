.PHONY: test lint eval-small eval-full demo

test:
	pytest -q

lint:
	ruff check .
	ruff format --check .

# ~30 questions, fake backend by default (free). Free real embeddings:
#   make eval-full BACKEND=local  (needs eval/requirements.txt, CPU torch)
# Optional paid run: make eval-small BACKEND=openai (caps apply, needs --yes)
BACKEND ?= fake
# Small runs write *-small results and never overwrite the committed
# full-run results or the README table.
eval-small:
	cd eval && python run_retrieval.py --backend $(BACKEND) --limit-questions 30 --max-questions 30 --suffix=-small
	cd eval && python run_answers.py --backend $(BACKEND) --limit-questions 30 --max-questions 30 --suffix=-small

# Full run. With the default fake backend this regenerates the fake
# results but update_readme.py refuses to replace the README local
# table with fake numbers (pass --allow-fake there only deliberately).
eval-full:
	cd eval && python build_dataset.py
	cd eval && python run_retrieval.py --backend $(BACKEND)
	cd eval && python run_answers.py --backend $(BACKEND)
	python eval/update_readme.py --backend $(BACKEND)

demo:
	docker compose -f Docker/docker-compose.yml --profile demo up --build
