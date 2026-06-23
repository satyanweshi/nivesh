# Nivesh — Agent Instructions

## Quick Start

```bash
# One-time setup
make setup                    # copies .env.example → .env, builds images
cp .env.example .env          # at minimum: set OPENAI_API_KEY or ANTHROPIC_API_KEY

# Full dev environment (live reload)
make dev                      # runs docker-compose.yml + docker-compose.dev.yml

# Production mode
make up / make down / make logs / make logs-backend / make logs-frontend
```

### Backend only (no Docker, local profile)
```bash
cd backend
./mvnw spring-boot:run -Dspring-boot.run.profiles=local   # embedded H2, no external deps
```

Use `./mvnw` (Maven wrapper), not system `mvn`.

## Repo Structure — What to Edit Where

| Area | Path | Entry point |
|---|---|---|
| **Backend parent POM** | `backend/pom.xml` | 12 modules, all versions/boms managed here |
| **App assembly / main class** | `backend/harness-app/` | Spring Boot entrypoint |
| **Domain model** | `backend/harness-core/`, `backend/fin-india/fin-india-core/` | Shared types, enums, state machines |
| **Agent runtime** | `backend/harness-agents/` | LLM multi-provider, SpEL policy engine |
| **AG-UI protocol (server)** | `backend/harness-agui/` | Event emission, SSE transport |
| **Collaboration / arena** | `backend/harness-collaboration/` | Message bus, task orchestration |
| **Persistence** | `backend/harness-persistence/` | JPA repos, Flyway migrations (`src/main/resources/db/migration/`) |
| **Web profile** | `backend/harness-web/` | WebFlux + AG-UI SSE endpoint |
| **Auth / security** | `backend/harness-security/` | RBAC, multi-tenancy |
| **Local profile** | `backend/harness-local/` | Spring Shell + embedded H2 |
| **Ingestion** | `backend/harness-ingestion/` | Document upload, parsing pipeline |
| **Financial connectors** | `backend/fin-india/fin-india-connectors/` | Stub connectors (NSE, BSE, RBI, SEBI) |
| **Frontend** | `frontend/` | React 19 + TS + Vite + CopilotKit AG-UI client. Run: `cd frontend && npm run dev` |
| **Sandbox** | `sandbox/` | Flask + RestrictedPython (financial computation). Run via Docker compose only. |

## Commands Summary

### Backend
```bash
# Test (all modules)
cd backend && ./mvnw test

# Single module test
cd backend && ./mvnw -pl harness-app test

# Lint (checkstyle)
cd backend && ./mvnw checkstyle:check

# Flyway migrations
cd backend && ./mvnw flyway:migrate -Dflyway.url=jdbc:postgresql://localhost:5432/nivesh
```

### Frontend
```bash
cd frontend && npm run build        # tsc typecheck + vite build (must pass in this order)
cd frontend && npm test             # vitest
cd frontend && npm run lint         # eslint .
```

### Sandbox
```bash
cd sandbox && python -m pytest
cd sandbox && python -m ruff check src/
```

### Full flow
```bash
make test        # backend + sandbox + frontend in sequence
make lint        # checkstyle + ruff + eslint
```

## Architecture Notes

- **Spring profiles**: `local` = embedded H2, no Redis, no external deps. `web` = PostgreSQL + Redis Pub/Sub (default). Dev mode via Docker compose always uses `local`.
- **Dev profile override** (`docker-compose.dev.yml:9`) forces `SPRING_PROFILES_ACTIVE=local` regardless of `.env`. Do not assume web profile is active in dev.
- **LLM config**: defaults to OpenRouter (`openrouter.ai`) — see `application.yml:6-10`. Override via env vars (`OPENAI_API_KEY`, `OLLAMA_BASE_URL`).
- **AG-UI events**: all frontend-facing communication (conversation, dashboard state, tool calls, interrupts) flows through a single SSE endpoint. No separate REST API for real-time data.
- **Sandbox isolation**: sandbox container is on `nivesh-backend` network only — cannot reach postgres, redis, or the internet. It calls backend via Docker internal DNS (`http://nivesh-backend:8080`).

## Environment Quirks

- `.env` must exist with at least one LLM API key set; service health checks will pass but agents won't function without it.
- Frontend dev uses `VITE_API_URL=http://localhost:8080` (not Docker internal DNS) — see `docker-compose.dev.yml:32`.
- Vite dev server proxies `/api` and `/ag-ui` to `localhost:8080` (`frontend/vite.config.ts:10-18`). This is separate from the Nginx proxy used in production.
- Maven cache is shared via named volume (`maven_cache`) across containers — do not remove it during development.
- No CI workflows or pre-commit hooks are configured yet.

## Testing Notes

- Backend tests use JUnit 5 + Mockito. No testcontainers in current config.
- Frontend build runs `tsc -b` before `vite build` (see `frontend/package.json:8`). TypeScript errors will surface at build time, not dev-server time.
- Sandbox uses RestrictedPython — any code submitted to it must conform to restricted syntax rules.
