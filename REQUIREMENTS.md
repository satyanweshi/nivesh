# Nivesh — Requirements

## 1. Product Overview

Nivesh is a multi-agent harness for collaborative, AI-augmented wealth management in India. It enables **Wealth Advisors** and **Investors** to work together with intelligent agents to discuss investment options, receive recommendations, track market data, and monitor portfolio performance — all backed by LLM-powered reasoning and rule-based compliance guardrails.

### 1.1 Product Name

**Nivesh** (Hindi: निवेश) — meaning "investment"

### 1.2 Tagline

Investment intelligence, orchestrated.

### 1.3 Target Users

| Persona | Role | Access Level |
|---|---|---|
| Wealth Advisor | Manages multiple investor portfolios, configures agent behavior, approves recommendations, overrides compliance flags | Full access to all client portfolios, can direct agents, set parameters |
| Investor | Views own portfolio, asks questions, receives recommendations, sets risk preferences | Own portfolio only, converses with agents, receives alerts |

### 1.4 Advisor-Investor Relationship

One-to-many (1:N) — one Wealth Advisor manages multiple Investors. Each Investor has exactly one primary Wealth Advisor.

---

## 2. Core Requirements

### 2.1 Dual Deployment

| Aspect | Local Version | Web Version |
|---|---|---|
| Target user | Individual developer / single user | Teams and organizations |
| Database | H2 (embedded, no setup) | PostgreSQL |
| Message bus | Spring Integration (in-process) | Redis Pub/Sub |
| Auth | None / basic config | OAuth2 + JWT |
| Multi-user | No | Yes, with RBAC |
| Secrets | Environment variables | HashiCorp Vault / AWS KMS |
| Offline | Full functionality | Degraded mode |

### 2.2 Deployment Models (Web Version)

- **SaaS (multi-tenant)**: Hosted service, multiple organizations share infrastructure
- **Self-hosted (single-tenant)**: Each organization runs their own instance behind their firewall

Both deployment models must be supported from day one.

### 2.3 Hybrid Agent Architecture

Agents combine LLM-powered reasoning with rule-based guardrails:

- **LLM layer**: Natural language understanding, narrative generation, flexible reasoning, document parsing
- **Rule layer**: SEBI regulations, risk thresholds, compliance constraints, data validation — encoded as SpEL predicates
- **Hard constraints**: Block agent actions that violate rules (e.g., insider trading window violations)
- **Soft constraints**: Flag and log actions that merit review (e.g., concentration approaching limits)

Neither LLM alone nor rules alone is sufficient for financial services.

### 2.4 AG-UI Protocol (Frontend ↔ Backend Communication)

Nivesh uses the **AG-UI (Agent-User Interaction) Protocol** as the standard for all frontend-backend communication. AG-UI is an open, lightweight, event-based protocol that standardizes how AI agents connect to user-facing applications.

#### Why AG-UI

Traditional REST/WebSocket APIs don't fit agentic applications because agents are:
- **Long-running** and stream intermediate work across multi-turn sessions
- **Nondeterministic** and can control UI dynamically
- **Mixed I/O** — text, structured data, tool calls, and state updates interleaved
- **Collaborative** — require human-in-the-loop interrupts and multi-agent composition

AG-UI addresses all of these through a unified event stream, replacing the need for separate conversation and dashboard APIs with a single protocol.

#### AG-UI Event Categories Used in Nivesh

| AG-UI Event Category | Nivesh Usage |
|---|---|
| **Lifecycle Events** (`RunStarted`, `StepStarted`, `StepFinished`, `RunFinished`) | Agent run lifecycle — document ingestion, portfolio analysis, research tasks |
| **Text Message Events** (`TextMessageStart/Content/End`) | Conversation messages between agents and humans |
| **Tool Call Events** (`ToolCallStart/Args/End/Result`) | Agent tool invocations (fetch market data, compute risk, check compliance) |
| **State Management** (`StateSnapshot`, `StateDelta`, `MessagesSnapshot`) | Dashboard state — portfolio summary, risk metrics, allocation data synced via JSON Patch |
| **Activity Events** (`ActivitySnapshot`, `ActivityDelta`) | In-progress task updates — document parsing progress, analysis steps |
| **Reasoning Events** (`ReasoningMessageStart/Content/End`) | Agent thinking visibility — show why a recommendation was made |
| **Interrupts** (`RunFinished` with `outcome.interrupt`) | Human-in-the-loop — advisor approval for trades, compliance escalation, tracker activation |
| **Custom Events** | Nivesh-specific events — portfolio document uploaded, tracker threshold crossed, SEBI alert |

#### Conversation + Dashboard via AG-UI

The UX combines two views, both powered by the same AG-UI event stream:

- **Conversation view**: Rendered from `TextMessage*`, `ToolCall*`, and `MessagesSnapshot` events
- **Dashboard view**: Rendered from `StateSnapshot`/`StateDelta` events — portfolio data as shared state with event-sourced diffs

Agent messages reference dashboard data via shared state keys (e.g., agent says "Your IT exposure is 42%" and the frontend links this to the allocation widget via state path).

#### Human-in-the-Loop via Interrupts

AG-UI's interrupt mechanism maps directly to Nivesh's approval workflows:

| Scenario | Interrupt Type | Flow |
|---|---|---|
| Advisor approves recommendation | `tool_call` (reason: "tool_call") | Agent proposes → RunFinished with interrupt → Advisor approves/resumes |
| Investor activates tracker | `confirmation` (reason: "confirmation") | Agent suggests tracker → RunFinished with interrupt → Investor confirms/resumes |
| Compliance escalation | `input_required` (reason: "input_required") | Compliance agent blocks → RunFinished with interrupt → Advisor provides input/resumes |
| Trade review | `tool_call` with approve-with-edits | Agent proposes trade → Advisor edits parameters → Resumes |

#### AG-UI Java SDK

Nivesh uses the official AG-UI Java SDK (`com.agui` packages) for server-side event emission:

- `com.agui.core` — Event types, messages, state, tools, context
- `com.agui.client` — Agent base class, subscriber interfaces
- `com.agui.http` — SSE transport for streaming events to clients

Transport: HTTP SSE (Server-Sent Events) for both local and web deployments.

#### Frontend Client

The frontend (separate project) consumes AG-UI events via CopilotKit or a custom AG-UI client. The backend is frontend-agnostic — any AG-UI-compatible client works.

### 2.5 Multi-Agent Collaboration (Internal: A2A Protocol)

Multiple agents collaborate in shared **Arenas** (collaboration workspaces):

- Humans are first-class arena participants, not just observers
- Agents communicate via a message bus (request/response/broadcast)
- Shared context (blackboard pattern) allows agents to access arena state
- Task decomposition: a single user request can spawn multiple parallel agent tasks
- Human-in-the-loop: key decisions require human approval (via AG-UI interrupts)

Note: While frontend-backend communication uses AG-UI, agent-to-agent coordination within the harness uses an internal message bus (Spring Integration for local, Redis Pub/Sub for web). This is complementary to AG-UI — AG-UI governs the user-facing interface, while A2A-style coordination handles inter-agent communication.

---

## 3. Domain Requirements — Financial Services (India)

### 3.1 Portfolio Monitoring

- Support equity (NSE/BSE), mutual funds, debt, and fixed deposits
- INR monetary values must use `BigDecimal` — no floating point arithmetic
- Compute portfolio-level metrics: XIRR, CAGR, absolute return, annualized return
- Track asset allocation, sector exposure, market cap distribution
- Monitor risk metrics: volatility, VaR, concentration risk, correlation

### 3.2 Document Ingestion

Accept and parse Indian financial documents:

| Document Type | Source | Key Data Extracted |
|---|---|---|
| CAS (Consolidated Account Statement) | CDSL/NSDL | Demat holdings, transactions |
| MF Statement | CAMS/KFintech | Mutual fund units, NAV, folio details |
| Contract Notes | Broker (Zerodha, Groww, etc.) | Trade details, brokerage, STT |
| P&L Report | Broker | Realized/unrealized gains, tax info |

Ingestion pipeline:
1. Accept PDF/image uploads
2. Classify document type (LLM)
3. Extract structured data (LLM with JSON output + rules for validation)
4. Validate extracted data (ISIN checksums, date sanity, quantity/price consistency)
5. Merge into unified portfolio model (resolve duplicates across documents)

### 3.3 Market Research

- Sector-level analysis (banking, IT, pharma, auto, FMCG, etc.)
- Macroeconomic factor tracking (RBI repo rate, inflation, forex, GDP)
- Earnings call analysis and commentary
- Regulatory change monitoring (RBI circulars, SEBI notifications)
- All insights must be correlated to the investor's actual portfolio holdings

### 3.4 Compliance (SEBI)

- Portfolio concentration limits per SEBI regulations
- Prohibited trade detection
- Insider trading window monitoring
- All compliance checks are hard constraints — agents cannot bypass them

### 3.5 Compliance (SOC2)

- SOC2 Trust Service Criteria mapped to harness policies
- Immutable audit log of every agent action, policy evaluation, and artifact change
- Evidence collection for SOC2 certification
- Continuous monitoring of controls (encryption, access logs, change management)

### 3.6 Alerting & Tracking

- Agent-suggested trackers based on portfolio composition:
  - Price thresholds (e.g., "Track HDFC Bank below ₹1500")
  - Exposure thresholds (e.g., "Alert if IT sector > 40%")
  - Macro triggers (e.g., "Alert on RBI rate decisions")
- Investor activates/adjusts suggested trackers
- Ongoing monitoring via dashboard and conversation notifications

---

## 4. Agent Specifications

### 4.1 Agent Roles

| Agent | Primary Function | Type | Trigger |
|---|---|---|---|
| Document Ingestion Agent | Parse CAS, MF statements, contract notes | Hybrid (LLM extraction + rule validation) | Document upload |
| Portfolio Analysis Agent | Compute performance, allocation, risk metrics | Hybrid (rules for math, LLM for narrative) | After ingestion, on demand |
| Research Agent | Market, sector, macro insights relevant to portfolio | LLM-heavy (rules for source validation) | Scheduled, on demand, event-driven |
| Reporting Agent | Portfolio summaries, dashboards, SEBI filings | Template-driven + LLM for narrative | On demand, scheduled |
| Alerting Agent | Threshold monitoring, anomaly detection, escalation | Rule-based (LLM for explanation) | Continuous, event-driven |
| Compliance Agent | SEBI regulation checks, SOC2 control validation | Heavily rule-based (LLM for interpretation) | Before any trade/action, continuous |

### 4.2 Agent Capabilities

Each agent has:
- **Identity**: Unique ID, name, role, capabilities
- **Context**: Project/arena-specific configuration and memory
- **LLM config**: Provider, model, temperature, system prompt
- **Rule constraints**: SpEL predicates evaluated before and after LLM calls
- **Tools**: Functions the agent can invoke (API calls, calculations, data queries)
- **Audit trail**: Every action logged immutably

### 4.3 Task Lifecycle

```
PENDING → ASSIGNED → IN_PROGRESS → REVIEW → COMPLETED
                                          ↘ FAILED
                                          ↘ CANCELLED
```

- Tasks can be decomposed into subtasks
- Subtasks assigned to agents based on role, capability, and availability
- Parent task aggregates subtask results
- Human-in-the-loop: specific task types require human approval before completion

---

## 5. Architecture Requirements

### 5.1 Technology Stack

| Layer | Technology |
|---|---|
| **Backend Language** | Java 21 |
| **Backend Framework** | Spring Boot 3.3 |
| **Agent-User Protocol** | AG-UI (event-based, SSE transport, Java SDK) |
| **Frontend** | React 19 + TypeScript + Vite |
| **Frontend AG-UI** | CopilotKit React SDK |
| **Sandbox** | Python 3.12 + Flask + RestrictedPython |
| **Data** | Spring Data JPA, Hibernate, Flyway |
| **Database** | PostgreSQL 16 (web), H2 (local) |
| **Messaging (internal)** | Spring Integration (local), Redis Pub/Sub (web) |
| **LLM** | Spring AI (multi-provider: OpenAI, Anthropic, Ollama) |
| **Rules** | SpEL + custom predicates |
| **Resilience** | Resilience4j |
| **Security** | Spring Security, OAuth2, JWT |
| **Testing** | JUnit 5, Mockito, Testcontainers, WireMock, Vitest |
| **Reverse Proxy** | Nginx |
| **Build** | Maven (backend), npm (frontend), Docker Compose |
| **API Docs** | SpringDoc OpenAPI |
| **Package** | `io.agentharness.*` |

### 5.2 Monorepo Structure

```
nivesh/
├── README.md
├── REQUIREMENTS.md
├── Makefile                           # Common commands
├── docker-compose.yml                 # Production
├── docker-compose.dev.yml             # Dev overrides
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
│   ├── harness-local/                # Local app (Spring Shell + REST, embedded H2)
│   ├── harness-web/                  # Web app (WebFlux + AG-UI SSE endpoint)
│   ├── harness-security/             # Auth, RBAC, multi-tenancy, secrets
│   ├── harness-app/                  # Application assembly (Spring Boot main class)
│   └── fin-india/
│       ├── fin-india-core/           # Domain model: Portfolio, Holding, SEBI, INR
│       ├── fin-india-agents/         # 6 specialized agents
│       └── fin-india-connectors/     # Stub connectors (NSE, BSE, RBI, SEBI, CAMS)
│
├── frontend/                          # React 19 + TypeScript + Vite
│   ├── package.json
│   ├── vite.config.ts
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
├── sandbox/                           # Python 3.12 sandbox for financial computation
│   ├── requirements.txt
│   ├── config/
│   │   └── default.env
│   └── src/
│       ├── server.py                  # Flask API server
│       ├── executor.py               # Sandboxed code execution engine
│       ├── routes.py                 # API routes (execute, analyze, xirr)
│       └── health.py                 # Health check
│
├── infra/                             # Infrastructure configuration
│   ├── docker/
│   │   ├── backend/Dockerfile        # Multi-stage Java 21 build
│   │   ├── frontend/Dockerfile       # Multi-stage Node 22 + Nginx
│   │   ├── sandbox/Dockerfile        # Python 3.12 sandbox
│   │   └── nginx/
│   │       ├── Dockerfile            # Nginx reverse proxy
│   │       └── nginx.conf            # Route config
│   └── scripts/
│       ├── setup.sh
│       └── healthcheck.sh
│
└── docs/                              # Documentation
    └── blog/                          # Blog series source
```

### 5.3 Sandbox Service (Python)

The sandbox is an isolated Python microservice for financial computations that are poorly suited to Java:

| Capability | Python Libraries | Why Not Java |
|---|---|---|
| XIRR / CAGR / VaR calculations | `numpy-financial`, `scipy` | Python has mature financial math libraries |
| Portfolio Monte Carlo simulations | `numpy`, `pandas` | Prototyping speed, Jupyter compatibility |
| Document parsing (PDF/OCR) | `PyPDF2`, `pdfplumber`, `pytesseract` | Python PDF libraries are more complete |
| Agent-generated analysis scripts | `RestrictedPython` | Dynamic execution with safety constraints |
| Risk model prototyping | `scipy.stats`, `statsmodels` | Easier experimentation for quantitative analysts |

**Sandbox API:**

```
POST   /execute              # Execute arbitrary Python code (sandboxed)
POST   /analyze/portfolio    # Run portfolio analysis on holdings
POST   /analyze/xirr         # Compute XIRR from cashflows
GET    /health               # Health check
```

**Security constraints:**
- Network-isolated (Docker network: `nivesh-backend` only, no internet)
- Resource limits: timeout (30s default), memory (512MB), output size (10K chars)
- Code validation via RestrictedPython before execution
- Non-root user (`sandbox:sandbox`)
- No write access to filesystem except `/tmp`

### 5.4 Docker Compose Services

| Service | Image | Port | Description |
|---|---|---|---|
| `nivesh-backend` | Java 21 Spring Boot | 8080 | Main application (AG-UI + REST API) |
| `nivesh-sandbox` | Python 3.12 Flask | 8090 | Isolated financial computation sandbox |
| `nivesh-frontend` | Node 22 + Nginx | 3000 | React frontend |
| `nginx` | Nginx | 80 | Reverse proxy (routes /api + /ag-ui → backend, / → frontend) |
| `postgres` | PostgreSQL 16 | 5432 | Primary database |
| `redis` | Redis 7 | 6379 | Message bus + caching |

**Network isolation:**
- `nivesh-backend` — can reach `postgres`, `redis`, `nivesh-sandbox`, `nivesh-frontend`
- `nivesh-sandbox` — can reach `nivesh-backend` only (no internet, no frontend, no DB)
- `nivesh-frontend` — can reach `nivesh-backend` only
- `postgres` — can be reached by `nivesh-backend` only
- `redis` — can be reached by `nivesh-backend` only

### 5.5 Core Abstractions

| Abstraction | Description |
|---|---|
| Agent | Identity, role, capabilities, LLM config, rule constraints |
| Task | Unit of work with state machine (PENDING → ASSIGNED → IN_PROGRESS → REVIEW → COMPLETED/FAILED) |
| Project | Scoped context (e.g., "Portfolio X monitoring") |
| Arena | Collaboration space where agents and humans interact on shared context |
| Message | Inter-agent and agent-human communication (request/response/broadcast) |
| Artifact | Shared output (reports, alerts, dashboards) with versioning |
| Policy | SpEL-based rule predicate (hard constraint or soft constraint) |
| Event | Immutable record of any action (feeds unified event log) |
| AG-UI Event Stream | All frontend-facing communication via AG-UI events (TextMessage, StateSnapshot, ToolCall, Interrupt, etc.) |
| Shared State | Portfolio/dashboard data synced to frontend via AG-UI StateSnapshot/StateDelta (JSON Patch) |
| Interrupt | AG-UI mechanism for human-in-the-loop pauses (advisor approval, tracker activation, compliance escalation) |

### 5.6 Security & Access Control

- **Roles**: ADMIN, PORTFOLIO_MANAGER (Wealth Advisor), INVESTOR, COMPLIANCE_OFFICER, VIEWER
- **Advisor access**: All portfolios of assigned investors
- **Investor access**: Own portfolio only
- **Agent permissions**: Scoped to project/arena
- **Multi-tenancy**: Schema-per-tenant isolation (web version)
- **Secrets**: Environment variables (local), HashiCorp Vault / AWS KMS (web)

### 5.7 Audit & Compliance

- Every agent action, policy evaluation, artifact change, and human action logged immutably
- Audit log cannot be modified or deleted
- SOC2 control evidence auto-generated from audit trail
- SEBI regulatory checks enforced as hard constraints

---

## 6. Frontend Requirements

### 6.1 Frontend Stack

| Layer | Technology | Purpose |
|---|---|---|
| Framework | React 19 + TypeScript 5.7 | UI framework |
| Build | Vite 6 | Dev server, HMR, bundling |
| AG-UI Client | CopilotKit React SDK | AG-UI event consumption |
| State Management | Zustand | Global app state |
| Data Fetching | TanStack Query | REST API queries |
| Charts | Recharts | Portfolio allocation, performance, risk |
| Styling | Tailwind CSS 4 | Utility-first CSS |
| Icons | Lucide React | Icon library |

### 6.2 Frontend Architecture

```
frontend/src/
├── app/                    # App shell, routing (React Router)
├── components/
│   ├── conversation/       # Chat messages, agent responses, interrupts
│   ├── dashboard/          # Portfolio summary, allocation, risk, performance
│   ├── trackers/           # Tracker suggestions, activation, management
│   ├── documents/          # Upload, ingestion progress, extraction results
│   └── shared/             # Buttons, modals, toasts, layout
├── hooks/
│   ├── useAgUi.ts          # AG-UI event stream hook
│   ├── useSharedState.ts   # Zustand + AG-UI StateDelta
│   ├── useInterrupt.ts     # Human-in-the-loop interrupt handler
│   └── usePortfolio.ts     # TanStack Query for portfolio REST APIs
├── lib/
│   ├── agui/               # AG-UI client configuration
│   ├── api/                # REST API client (TanStack Query + Axios)
│   └── types/              # TypeScript type definitions
└── styles/                 # Tailwind CSS entry point
```

### 6.3 View Composition

The frontend composes **two views** from a single AG-UI event stream:

| View | AG-UI Events | React Rendering |
|---|---|---|
| **Conversation** | `TextMessage*`, `MessagesSnapshot`, `ToolCall*`, `Reasoning*` | `useAgUi` hook → message list with streaming |
| **Dashboard** | `StateSnapshot`, `StateDelta` | `useSharedState` hook → Zustand store → chart components |
| **Progress** | `ActivitySnapshot`, `ActivityDelta` | `useAgUi` hook → progress indicators |
| **Approvals** | `RunFinished { outcome: { type: "interrupt" } }` | `useInterrupt` hook → modal/dialog |

### 6.4 Key Screens

| Screen | Description |
|---|---|
| Portfolio Dashboard | Holdings, allocation pie chart, performance line chart, risk metrics |
| Conversation | Full AG-UI conversation thread with agent responses and tool call visibility |
| Document Upload | Drag-and-drop upload, ingestion progress (ActivitySnapshot), extraction results |
| Tracker Management | Agent-suggested trackers (via interrupt), active trackers, alert history |
| Risk Analysis | VaR, sector exposure, concentration risk — charts from shared state |
| Compliance Flags | SEBI regulation violations, compliance status |

---

## 7. API Requirements

### 7.1 AG-UI Endpoint (Primary Frontend Interface)

The primary frontend-backend interface is the **AG-UI protocol** over HTTP SSE. All agent interactions, conversation messages, dashboard state updates, tool calls, and human-in-the-loop interrupts flow through a single AG-UI event stream.

```
POST   /ag-ui/{agentId}               # AG-UI agent endpoint (SSE stream)
                                       # Accepts: RunAgentInput (messages, tools, context, resume)
                                       # Returns: SSE stream of AG-UI events
                                       # Events: RunStarted, TextMessage*, ToolCall*, StateSnapshot,
                                       #          StateDelta, MessagesSnapshot, ActivitySnapshot,
                                       #          ActivityDelta, RunFinished (with optional interrupt)
```

The AG-UI endpoint handles:
- **Conversation**: `TextMessage*` events for streaming agent responses
- **Dashboard state**: `StateSnapshot`/`StateDelta` events for portfolio data (JSON Patch)
- **Tool calls**: `ToolCall*` events when agents invoke market data or computation tools
- **Activity progress**: `ActivitySnapshot`/`ActivityDelta` for ingestion/analysis progress
- **Reasoning visibility**: `Reasoning*` events for agent thinking steps
- **Human-in-the-loop**: `RunFinished` with `outcome.interrupt` for approvals and confirmations
- **Custom events**: Portfolio-specific events (document uploaded, alert triggered, tracker crossed)

### 7.2 REST APIs (Supplementary — CRUD & Management)

REST endpoints handle non-streaming operations: project setup, document upload, tracker management, and admin tasks.

```
# Project & Agent Management
POST   /api/v1/projects                                       # Create project
GET    /api/v1/projects/{id}                                  # Get project details
POST   /api/v1/agents                                         # Register/configure agent
GET    /api/v1/tasks?project={id}                             # List tasks
POST   /api/v1/tasks                                          # Create task

# Document Ingestion
POST   /api/v1/portfolios/{id}/documents                      # Upload document(s)
GET    /api/v1/portfolios/{id}/documents                      # List uploaded documents
GET    /api/v1/portfolios/{id}/documents/{docId}/status       # Ingestion status

# Tracker Management
GET    /api/v1/portfolios/{id}/trackers/suggestions           # Agent-suggested trackers
POST   /api/v1/portfolios/{id}/trackers                       # Activate a tracker
GET    /api/v1/portfolios/{id}/trackers                        # List active trackers
DELETE /api/v1/portfolios/{id}/trackers/{trackerId}           # Deactivate a tracker

# Portfolio Data (REST fallback for initial load / full refresh)
GET    /api/v1/portfolios/{id}/summary                        # Portfolio snapshot
GET    /api/v1/portfolios/{id}/risk                            # Risk metrics
GET    /api/v1/portfolios/{id}/allocation                      # Asset allocation
GET    /api/v1/portfolios/{id}/performance                    # Historical performance
GET    /api/v1/alerts?portfolio={id}                           # Active alerts
```

### 7.3 Sandbox APIs (Python Service)

The sandbox service exposes REST APIs for financial computation. The backend orchestrates calls to the sandbox; the frontend does not call the sandbox directly.

```
POST   /execute              # Execute arbitrary Python code (sandboxed)
                             # Body: { "code": "...", "language": "python", "timeout": 30, "context": {} }
                             # Response: { "success": true, "result": {...} }

POST   /analyze/portfolio    # Run portfolio analysis on holdings
                             # Body: { "holdings": [...], "analysis_type": "summary" }
                             # Response: { "success": true, "result": { "total_value": ..., "sector_allocation": ... } }

POST   /analyze/xirr         # Compute XIRR from cashflows
                             # Body: { "cashflows": [{ "date": "2024-01-01", "amount": -100000 }, ...] }
                             # Response: { "success": true, "result": { "xirr": 0.1245 } }

GET    /health               # Health check
                             # Response: { "status": "healthy", "python_version": "3.12.x", ... }
```

### 7.3 AG-UI Event → Nivesh Feature Mapping

| Nivesh Feature | AG-UI Event Type | Direction | Description |
|---|---|---|---|
| Agent conversation response | `TextMessageStart/Content/End` | Server → Client | Streaming agent messages |
| Portfolio dashboard update | `StateSnapshot` / `StateDelta` | Server → Client | Full snapshot or incremental JSON Patch |
| Conversation history sync | `MessagesSnapshot` | Server → Client | Full message history on connect/reconnect |
| Agent starts a step | `StepStarted` | Server → Client | "Analyzing portfolio..." / "Checking compliance..." |
| Agent calls a tool | `ToolCallStart/Args/End/Result` | Server → Client | Fetching market data, computing risk metrics |
| Agent thinking/reasoning | `ReasoningStart/MessageContent/End` | Server → Client | Why the agent made a recommendation |
| Document ingestion progress | `ActivitySnapshot` / `ActivityDelta` | Server → Client | Parsing CAS page 3 of 12, extracting holdings... |
| Advisor approval required | `RunFinished { outcome: { type: "interrupt" } }` | Server → Client | Trade needs advisor approval |
| Investor tracker confirmation | `RunFinished { outcome: { type: "interrupt" } }` | Server → Client | "Activate IT sector exposure tracker at 40%?" |
| Resume after approval | `RunAgentInput.resume` | Client → Server | Advisor approves/resolves interrupt |
| Custom: alert triggered | `Custom { name: "ALERT_TRIGGERED" }` | Server → Client | Tracker threshold crossed notification |
| Custom: document uploaded | `Custom { name: "DOCUMENT_UPLOADED" }` | Server → Client | New document ready for processing |

---

## 8. PoC Scope

### 8.1 In Scope (PoC)

- AG-UI SSE endpoint for agent interaction (conversation, state, interrupts)
- Document upload and ingestion (CAS, MF statements, contract notes)
- Portfolio parsing and view generation (performance, allocation, risk)
- Market insights relevant to portfolio holdings
- Suggested trackers with activation by Investor (via AG-UI interrupt)
- REST APIs for CRUD operations (project setup, document upload, tracker management)
- Sandbox service for financial computation (XIRR, portfolio analysis)
- Docker Compose setup with backend, sandbox, frontend, PostgreSQL, Redis, Nginx
- Local deployment profile (H2, in-memory bus, single user)
- Wealth Advisor role present but not primary — PoC focuses on Investor flow
- Stub connectors for market data (NSE, BSE, RBI, SEBI)
- React frontend with conversation view and basic dashboard

### 8.2 Out of Scope (PoC → Phase 2+)

- Real market data connectors
- Multi-tenancy (web version)
- OAuth2/JWT authentication
- Wealth Advisor multi-investor view
- SOC2 compliance features
- Self-hosted and SaaS deployment profiles
- Spring Shell CLI (local version)

---

## 9. Blog Series

| # | Title | Style | Est. Words |
|---|---|---|---|
| 1 | What Is an Agent Harness? | Conceptual | ~1200 |
| 2 | Why Financial Services? Why India? | Conceptual | ~1000 |
| 3 | The PoC — Upload Your Portfolio, Get Insights | Mixed | ~1500 |
| 4 | Architecture Decisions — Why This Stack? | Technical | ~2000 |
| 4.5 | Monorepo, Docker Compose, and the Sandbox | Technical | ~1500 |
| 5 | The Core Domain Model | Technical + code | ~2500 |
| 6 | Building the Agent Runtime | Deep-dive + code | ~3000 |
| 7 | Document Ingestion — Teaching Agents to Read CAS Statements | Deep-dive + code | ~2500 |
| 8 | Multi-Agent Collaboration in Practice | Technical + diagrams | ~2000 |
| 9 | Conversation Meets Dashboard — via AG-UI | Conceptual + technical | ~2000 |
| 9.5 | AG-UI Deep Dive — Wiring the Frontend to Agent Backends | Technical + code | ~2500 |
| 9.75 | Building the Frontend — React + AG-UI + Dashboard | Technical + code | ~2500 |
| 10 | Compliance as Code | Conceptual + code | ~2000 |
| 11 | Security, Tenants & Deployment | Technical | ~1500 |
| 12 | What I Learned Building This | Reflective | ~1000 |

Platform: Separate static site (Hugo/Gatsby — TBD).

---

## 10. Non-Functional Requirements

| Requirement | Target |
|---|---|
| API response time (p95) | < 500ms (excluding LLM calls) |
| LLM call timeout | 30s (configurable) |
| Sandbox execution timeout | 30s (configurable) |
| Document ingestion (per page) | < 10s |
| Concurrent users (web) | 100 (initial) |
| Uptime (web) | 99.5% |
| Data retention | Audit log: 7 years (SEBI requirement) |
| Encryption | At rest (AES-256) and in transit (TLS 1.3) |
| Sandbox isolation | No network access, memory limit, non-root user |
| Docker image size (backend) | < 300MB |
| Docker image size (sandbox) | < 500MB |
| Docker image size (frontend) | < 50MB (Nginx + static) |
| Localization | English (initial), Hindi (Phase 2) |