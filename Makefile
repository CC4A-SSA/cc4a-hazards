.PHONY: install check lint format types test hygiene docs docs-serve

install:        ## Install the locked environment
	uv sync --group docs

check: lint types test hygiene  ## Everything CI runs

lint:           ## Lint and check formatting
	uv run ruff check .
	uv run ruff format --check .

format:         ## Fix formatting and auto-fixable lint
	uv run ruff format .
	uv run ruff check --fix .

types:          ## Static type check
	uv run mypy

test:           ## Unit tests with coverage
	uv run pytest --cov

hygiene:        ## No private addresses or credentials in tracked files
	scripts/check_hygiene.sh

docs:           ## Build the documentation, failing on warnings
	uv run --group docs mkdocs build --strict

docs-serve:     ## Serve the documentation locally
	uv run --group docs mkdocs serve
