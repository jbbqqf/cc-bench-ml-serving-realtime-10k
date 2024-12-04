.PHONY: help install install-serving lint test fmt run warmup clean

PY ?= python3
VENV ?= .venv
PORT ?= 8080

help:
	@echo "targets: install install-serving lint test fmt run warmup clean"

install:
	$(PY) -m venv $(VENV)
	$(VENV)/bin/pip install -U pip
	$(VENV)/bin/pip install -e ".[dev]"

# pulls in tensorflow + torch; only needed to actually load models locally
install-serving:
	$(VENV)/bin/pip install -e ".[dev,serving]"

lint:
	$(VENV)/bin/ruff check src tests
	$(VENV)/bin/mypy src/pulse || true   # advisory; tf/torch are untyped here

test:
	$(VENV)/bin/pytest

fmt:
	$(VENV)/bin/ruff format src tests

# local dev server with autoreload
run:
	$(VENV)/bin/uvicorn pulse.app:create_app --factory --reload --port $(PORT)

clean:
	rm -rf build dist *.egg-info .pytest_cache .mypy_cache .ruff_cache model_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
