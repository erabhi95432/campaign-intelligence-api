.PHONY: install test lint run migrate

install:
	python -m pip install -e ".[dev]"

test:
	pytest

lint:
	ruff check .

run:
	uvicorn app.main:app --reload

migrate:
	alembic upgrade head
