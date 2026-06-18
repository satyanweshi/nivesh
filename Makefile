.PHONY: help dev build up down logs clean test lint

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

# ─── Development ────────────────────────────────────────────────────

dev: ## Start all services in dev mode (live reload, debugging)
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build

up: ## Start all services in production mode
	docker compose up --build -d

down: ## Stop all services
	docker compose down

logs: ## Tail logs from all services
	docker compose logs -f

logs-backend: ## Tail backend logs
	docker compose logs -f nivesh-backend

logs-sandbox: ## Tail sandbox logs
	docker compose logs -f nivesh-sandbox

logs-frontend: ## Tail frontend logs
	docker compose logs -f nivesh-frontend

# ─── Build ──────────────────────────────────────────────────────────

build: ## Build all Docker images
	docker compose build

build-backend: ## Build backend image only
	docker compose build nivesh-backend

build-sandbox: ## Build sandbox image only
	docker compose build nivesh-sandbox

build-frontend: ## Build frontend image only
	docker compose build nivesh-frontend

# ─── Clean ──────────────────────────────────────────────────────────

clean: ## Remove containers, volumes, and images
	docker compose down -v --rmi local

prune: ## Remove all dangling Docker resources
	docker system prune -f

# ─── Test ───────────────────────────────────────────────────────────

test-backend: ## Run backend tests
	cd backend && ./mvnw test

test-sandbox: ## Run sandbox tests
	cd sandbox && python -m pytest

test-frontend: ## Run frontend tests
	cd frontend && npm test

test: test-backend test-sandbox test-frontend ## Run all tests

# ─── Lint ───────────────────────────────────────────────────────────

lint-backend: ## Lint backend code
	cd backend && ./mvnw checkstyle:check

lint-sandbox: ## Lint sandbox code
	cd sandbox && python -m ruff check src/

lint-frontend: ## Lint frontend code
	cd frontend && npm run lint

lint: lint-backend lint-sandbox lint-frontend ## Lint all code

# ─── Database ───────────────────────────────────────────────────────

db-shell: ## Open PostgreSQL shell
	docker compose exec postgres psql -U nivesh -d nivesh

db-migrate: ## Run Flyway migrations
	cd backend && ./mvnw flyway:migrate -Dflyway.url=jdbc:postgresql://localhost:5432/nivesh

# ─── Setup ───────────────────────────────────────────────────────────

setup: ## Initial setup (copy .env, build images)
	cp -n .env.example .env || true
	docker compose build