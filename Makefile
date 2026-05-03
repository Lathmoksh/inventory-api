# ERP Intelligence Layer - Makefile

.PHONY: help install test run docker-build docker-up docker-down clean demo lint

help: ## Show this help
	@echo "ERP Intelligence Layer - Available Commands"
	@echo "==========================================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

install: ## Install dependencies
	pip install -r requirements.txt

test: ## Run all tests
	pytest tests/ -v --tb=short

test-cov: ## Run tests with coverage
	pytest tests/ --cov=app --cov-report=html --cov-report=term

run: ## Run the API server locally
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

docker-build: ## Build Docker image
	docker-compose build

docker-up: ## Start all services with Docker Compose
	docker-compose up -d

docker-down: ## Stop all services
	docker-compose down

docker-logs: ## View Docker logs
	docker-compose logs -f api

demo: ## Run the CLI demo
	python scripts/demo.py

lint: ## Run code linting
	flake8 app/ tests/ --max-line-length=120 --exclude=__pycache__

format: ## Format code with black
	black app/ tests/ --line-length=120

clean: ## Clean generated files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache/ htmlcov/ .coverage

seed: ## Seed vector DB with schema docs
	curl -X POST http://localhost:8000/api/v1/ingest/schema 		-H "Authorization: Bearer $$(curl -s -X POST http://localhost:8000/api/v1/auth/token | jq -r '.access_token')"
