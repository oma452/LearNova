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
eval-small:
	cd eval && python run_retrieval.py --backend $(BACKEND) --limit-questions 30 --max-questions 30
	cd eval && python run_answers.py --backend $(BACKEND) --limit-questions 30 --max-questions 30

eval-full:
	cd eval && python build_dataset.py
	cd eval && python run_retrieval.py --backend $(BACKEND)
	cd eval && python run_answers.py --backend $(BACKEND)
	python eval/update_readme.py --backend $(BACKEND)

demo:
	docker compose -f Docker/docker-compose.yml --profile demo up --build
