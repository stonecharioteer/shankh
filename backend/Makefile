# Makefile for Shankha backend development

.PHONY: help install test test-unit test-integration test-websocket test-coverage lint format type-check clean dev

help:  ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install dependencies
	uv sync --dev

test:  ## Run all tests
	uv run pytest

test-unit:  ## Run unit tests only
	uv run pytest -m "not integration and not slow"

test-integration:  ## Run integration tests
	uv run pytest -m integration

test-websocket:  ## Run WebSocket tests
	uv run pytest -m websocket

test-coverage:  ## Run tests with coverage report
	uv run pytest --cov=. --cov-report=html --cov-report=term-missing

test-fast:  ## Run fast tests (exclude slow tests)
	uv run pytest -m "not slow"

lint:  ## Run linting
	uv run ruff check .
	uv run black --check .

format:  ## Format code
	uv run black .
	uv run ruff check --fix .

type-check:  ## Run type checking
	uv run mypy .

clean:  ## Clean up generated files
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage

dev:  ## Set up development environment
	uv sync --dev
	pre-commit install

ci-test:  ## Run tests as in CI
	uv run pytest --junitxml=test-results.xml --cov=. --cov-report=xml

docker-test:  ## Run tests in Docker environment
	docker compose -f docker-compose.test.yml up --build --abort-on-container-exit

# Development shortcuts
run:  ## Run the development server
	uv run uvicorn main:app --reload --host 0.0.0.0 --port 7845

debug:  ## Run with debugging enabled
	DEBUG=true uv run uvicorn main:app --reload --host 0.0.0.0 --port 7845