# Nivesh

> Hindi for "investment" — an agent harness for collaborative, AI-augmented wealth management.

Nivesh is a multi-agent harness that enables **Wealth Advisors** and **Investors** to collaboratively manage investment portfolios with intelligent agent support. It combines conversation and dashboards to deliver portfolio analysis, market insights, compliance monitoring, and proactive alerts — all backed by a hybrid architecture of LLM-powered reasoning and rule-based guardrails, connected to the frontend via the **AG-UI protocol**.

## Monorepo Structure

```
nivesh/
├── README.md
├── REQUIREMENTS.md
├── Makefile                           # Common commands (dev, build, test, lint)
├── docker-compose.yml                 # Production Docker Compose
├── docker-compose.dev.yml             # Dev overrides (live reload, debugging)
├── .env.example                       # Environment variable template
│
├── backend/                           # Java 21 / Spring Boot 3.3 (Maven multi-module)
│   ├── pom.xml                        # Parent POM
│   ├── harness-core/                  # Domain model, interfaces, events, state machines
│   ├── harness-agents/                # Agent runtime, LLM multi-provider, SpEL policy engine
│   ├── harness-agui/                  # AG-UI protocol layer (event emission, SSE, interrupts)
│   ├── harness-collaboration/        # Message bus, arena, task orchestration, event log
│   ├── harness-persistence/          # JPA repositories, H2/PostgreSQL, Flyway, audit log
│   ├── harness-ingestion/            # Document upload, parsing, extraction pipeline
│   ├── harness-local/                # Local app profile (Spring Shell + REST, embedded H2)
│   ├── harness-web/                  # Web app profile (WebFlux + AG-UI SSE endpoint)
│   ├── harness-security/             # Auth, RBAC (Advisor/Investor), multi-tenancy, secrets
│   ├── harness-app/                  # Application assembly (Spring Boot main class)
│   └── fin-india/
│       ├── fin-india-core/           # Domain model: Portfolio, Holding, SEBI, INR
│       ├── fin-india-agents/         # 6 specialized agents
│       └── fin-india-connectors/     # Stub connectors (NSE, BSE, RBI, SEBI, CAMS)
│
├── frontend/                           # React + TypeScript + Vite
│   ├── package.json
│   ├── vite.config.ts                 # Proxy to backend (dev mode)
│   ├── tsconfig.json
│   ├── index.html
│   ├── public/
│   └── src/
│       ├── app/                       # App shell, routing
│       ├── components/                # UI components (conversation, dashboard, trackers)
│       ├── hooks/                     # AG-UI event hooks, data hooks
│       ├── lib/                       # AG-UI client, API utilities
│       └── styles/                    # Tailwind CSS
│
├── sandbox/                            # Python sandbox for financial computation
│   ├── requirements.txt               # Python dependencies
│   ├── config/
│   │   └── default.env
│   └── src/
│       ├── server.py                  # Flask API server
│       ├── executor.py               # Sandboxed code execution engine
│       ├── routes.py                 # API routes (execute, analyze, xirr)
│       └── health.py                 # Health check
│
├── infra/                              # Infrastructure configuration
│   ├── docker/
│   │   ├── backend/
│   │   │   └── Dockerfile             # Multi-stage Java 21 build
│   │   ├── frontend/
│   │   │   └── Dockerfile             # Multi-stage Node 22 build + Nginx
│   │   ├── sandbox/
│   │   │   └── Dockerfile             # Python 3.12 sandbox
│   │   └── nginx/
│   │       ├── Dockerfile             # Nginx reverse proxy
│   │       └── nginx.conf             # Routes / → frontend, /api + /ag-ui → backend
│   └── scripts/
│       ├── setup.sh
│       └── healthcheck.sh
│
└── docs/                               # Documentation
    └── blog/                           # Blog series source
```

## Services (Docker Compose)

| Service | Image | Port | Description |
|---|---|---|---|
| `nivesh-backend` | Java 21 Spring Boot | 8080 | Main application (AG-UI + REST API) |
| `nivesh-sandbox` | Python 3.12 Flask | 8090 | Isolated code execution for financial analysis |
| `nivesh-frontend` | Node 22 + Nginx | 3000 | React frontend (dev) / Nginx static (prod) |
| `nginx` | Nginx | 80 | Reverse proxy (prod only) |
| `postgres` | PostgreSQL 16 | 5432 | Primary database (web profile) |
| `redis` | Redis 7 | 6379 | Message bus (web profile) + caching |

### Sandbox Service

The sandbox runs **isolated Python code** for financial computations that are poorly suited to Java:

| Capability | Why Python |
|---|---|
| XIRR / CAGR / VaR calculations | `numpy-financial`, `scipy` |
| Portfolio Monte Carlo simulations | `numpy`, `pandas` |
| Document parsing (PDF/OCR) | `PyPDF2`, `pdfplumber`, `pytesseract` |
| Agent-generated analysis scripts | Dynamic execution with timeouts |
| Risk model prototyping | Jupyter-compatible libraries |

The sandbox is **network-isolated** — it can only call the backend API, not the frontend or external services. Each execution runs with:
- Configurable timeout (default: 30s)
- Memory limits (default: 512MB)
- Output size limits (default: 10K chars)
- RestrictedPython for code validation

## Quick Start

```bash
# 1. Clone and configure
git clone https://github.com/varun/agent-harness.git
cd nivesh
cp .env.example .env
# Edit .env — add your LLM API keys

# 2. Start all services (development mode with live reload)
make dev

# 3. Access
# Frontend:  http://localhost:3000
# Backend:   http://localhost:8080
# AG-UI:     http://localhost:8080/ag-ui
# Sandbox:   http://localhost:8090/health
# PostgreSQL: localhost:5432
# Redis:     localhost:6379
```

### Production Mode

```bash
make up          # Start detached
make logs        # Tail logs
make down        # Stop
```

### Backend Only (Local Profile)

```bash
cd backend
./mvnw spring-boot:run -Dspring-boot.run.profiles=local
# Uses embedded H2, in-process message bus, no external dependencies
```

## AG-UI Protocol

Nivesh uses the [AG-UI (Agent-User Interaction) Protocol](https://docs.ag-ui.com) as the standard for all frontend-backend communication.

| AG-UI Feature | Nivesh Usage |
|---|---|
| **Streaming chat** | Agent conversation messages |
| **Shared state** | Dashboard data via JSON Patch (StateSnapshot/StateDelta) |
| **Tool calls** | Agent invokes market data, risk calculations |
| **Interrupts** | Human-in-the-loop: advisor approvals, tracker confirmations |
| **Activity progress** | Document ingestion, analysis steps |
| **Reasoning** | Why an agent made a recommendation |
| **Custom events** | Alert triggered, document uploaded, tracker crossed |

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                   Frontend (React + AG-UI Client)                │
│  Conversation view ←── AG-UI Event Stream ──→ Dashboard view    │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP SSE (AG-UI Protocol)
                           │ REST (CRUD)
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Nginx (Reverse Proxy)                          │
│  / → frontend    /api/* → backend    /ag-ui/* → backend          │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────┼──────────────────────────────────────┐
│                    Nivesh Backend (Spring Boot)                  │
│  ┌───────────┐ ┌──────────┐ ┌──────────────┐ ┌──────────────┐ │
│  │ AG-UI     │ │ Agent    │ │ Collaboration│ │ Ingestion    │ │
│  │ Layer     │ │ Runtime  │ │ Bus/Arena    │ │ Pipeline     │ │
│  └─────┬─────┘ └────┬─────┘ └──────┬───────┘ └──────┬───────┘ │
│        └──────┬──────┘             │                  │         │
│               │        ┌───────────┴────────────────┐          │
│               │        │     Shared Domain Model    │          │
│               │        │   (harness-core + fin-india)│          │
│               │        └────────────────────────────┘          │
│  ┌────────────┴──────────────────────┐                        │
│  │          Persistence Layer          │                        │
│  │   (JPA + Flyway + Audit Log)        │                        │
│  └────────────────────────────────────┘                        │
└──────────────────────────┬──────────────────────────────────────┘
                           │ REST
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Sandbox (Python)                               │
│  ┌──────────┐ ┌──────────────┐ ┌──────────────┐                │
│  │ XIRR/    │ │ Monte Carlo  │ │ Document     │                │
│  │ VaR calc │ │ simulation   │ │ Parsing      │                │
│  └──────────┘ └──────────────┘ └──────────────┘                │
│  Isolated: no network, resource limits, timeout enforcement     │
└─────────────────────────────────────────────────────────────────┘
```

## Stack

| Layer | Technology |
|---|---|
| **Backend Language** | Java 21 |
| **Backend Framework** | Spring Boot 3.3 |
| **Agent-User Protocol** | AG-UI (SSE, Java SDK) |
| **Frontend** | React 19 + TypeScript + Vite |
| **Frontend AG-UI** | CopilotKit React SDK |
| **Sandbox** | Python 3.12 + Flask + RestrictedPython |
| **Database** | PostgreSQL 16 (web), H2 (local) |
| **Messaging** | Spring Integration (local), Redis Pub/Sub (web) |
| **LLM** | Spring AI (OpenAI, Anthropic, Ollama) |
| **Rules** | SpEL + custom predicates |
| **Reverse Proxy** | Nginx |
| **Build** | Maven (backend), npm (frontend), Docker Compose |

## Make Commands

| Command | Description |
|---|---|
| `make dev` | Start all services in dev mode (live reload) |
| `make up` | Start production services (detached) |
| `make down` | Stop all services |
| `make build` | Build all Docker images |
| `make logs` | Tail all logs |
| `make logs-backend` | Tail backend logs |
| `make test` | Run all tests |
| `make lint` | Lint all code |
| `make db-shell` | Open PostgreSQL shell |
| `make setup` | Initial setup (copy .env, build images) |
| `make clean` | Remove containers, volumes, images |

## Documentation

- [Requirements](REQUIREMENTS.md)
- [AG-UI Protocol](https://docs.ag-ui.com)
- Blog series (coming soon)

## License

Private — All rights reserved.