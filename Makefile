.PHONY: install test test-backend test-frontend test-eval lint type-check clean

install: install-backend install-frontend

install-backend:
	cd backend && python -m uv pip install -e ".[dev]" --python .venv/Scripts/python.exe

install-frontend:
	cd frontend && npm ci

test: test-backend test-eval test-frontend

test-backend:
	cd backend && .venv/Scripts/python.exe -m pytest tests/ -q

test-frontend:
	cd frontend && npm test

test-eval:
	cd evaluation && python -m pytest tests/ -q

lint:
	cd backend && .venv/Scripts/python.exe -m ruff check src/ tests/

type-check:
	cd backend && .venv/Scripts/python.exe -m mypy src/fda_assistant/
	cd frontend && npm run lint

clean:
	rm -rf backend/.venv backend/.pytest_cache backend/src/fda_assistant/__pycache__
	rm -rf frontend/node_modules frontend/dist
	rm -rf infra/.build
