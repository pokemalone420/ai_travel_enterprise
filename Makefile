.PHONY: install backend frontend redis test pr

install:
	python -m venv .venv
	. .venv/bin/activate && pip install -r requirements.txt

redis:
	docker run -d --name tp-redis -p 6379:6379 redis:7

backend:
	. .venv/bin/activate && python -m uvicorn ai_travel_enterprise.backend.main:app --reload --port 8000

frontend:
	cd frontend && npm install && npm run dev

test:
	PYTHONPATH=$(shell pwd) python -m pytest -q

pr:
	sh scripts/create-pr.sh
