# What Is an Agent Harness?

> The seven components every production AI agent system needs.

You've built an agent. It works in a notebook. It answers questions, calls tools, maybe even coordinates with other agents. You demo it to your team. Everyone nods.

Then you try to put it in production.

The agent takes too long. It recommends things it shouldn't. It forgets what the user said three turns ago. Two agents give contradictory advice. There's no record of why a decision was made. The compliance team asks who approved a trade, and you have no answer.

What worked in a demo falls apart at scale. This isn't a bug in your agent. It's a missing layer of infrastructure.

You need a harness.

---

## From Test Harness to Agent Harness

Software engineers know what a test harness does. It sets up the environment, injects fixtures, runs the code under test, captures outputs, checks assertions, and reports results. The code being tested doesn't change — but the harness constrains it, observes it, and holds it accountable.

An agent harness does the same thing, but for autonomous systems:

| Test Harness | Agent Harness |
|---|---|
| Sets up the test environment | Sets up the agent's runtime context |
| Injects fixtures and mocks | Provides tools, data sources, and APIs |
| Runs the code under test | Runs the agent's LLM calls |
| Asserts expected behavior | Enforces policy compliance |
| Captures outputs | Captures actions, decisions, and artifacts |
| Isolates from external dependencies | Sandboxes dangerous operations |
| Reports test results | Maintains an immutable audit trail |
| Runs on CI schedule | Runs on event, schedule, or user trigger |

Both exist for the same reason: **left unchecked, the thing being run will behave unpredictably.** Code has bugs. Agents have hallucinations, misinterpretations, and goal drift. A harness doesn't prevent these — it makes them observable, containable, and accountable.

### The emerging consensus

The term "harness" is also being shaped by Birgitta Böckeler at Thoughtworks, whose article on [harness engineering for coding agents](https://martinfowler.com/articles/harness-engineering.html) defines it as "everything in an AI agent except the model itself." She frames the harness in terms of two control directions: **feedforward** (guides that steer the agent before it acts) and **feedback** (sensors that help it self-correct after it acts). She further distinguishes between **computational** controls (deterministic, fast, reliable — linters, type checkers, tests) and **inferential** controls (semantic, probabilistic — LLM-as-judge, AI code review).

This is a useful lens. Our Policy Engine is a computational feedforward control — deterministic rules evaluated before and after LLM calls. Our Audit Trail is a feedback control — recording what happened so both humans and agents can learn from it. But where Böckeler focuses on coding agents producing code, the seven components in this article address a different problem: autonomous agents operating in regulated domains where the outputs are financial recommendations, compliance judgments, and portfolio decisions. The stakes are higher, the regulations are explicit, and "almost always correct" is not acceptable.

---

## The Problem: Agents Are Not Like Software

Traditional software is deterministic. Same input, same output. You test it, you ship it, it works. When it breaks, you have logs, stack traces, and reproducible conditions.

Agents are different. They are:

- **Nondeterministic**: Same input can produce different outputs. An LLM might recommend reducing equity exposure today and increasing it tomorrow, based on the same data.
- **Long-running**: A portfolio analysis might involve multiple tool calls, LLM interactions, and human approvals spanning minutes.
- **Mixed I/O**: They produce both structured data (risk metrics) and unstructured text (investment recommendations) in the same workflow.
- **Collaborative**: Multiple agents may work on the same task simultaneously, potentially contradicting each other.
- **Autonomous but accountable**: They make decisions on behalf of users, but those decisions must be traceable, justifiable, and sometimes reversible.

IBM's Think 2026 keynote put it plainly: *"Variability becomes risk. Scale introduces complexity. Autonomy demands accountability."* Forrester calls the gap between demo and production "enormous" and identifies orchestration layers as the critical missing piece.

Anthropic, in their widely-read guide on building effective agents, recommends starting simple and adding complexity only when needed. They warn that frameworks "often create extra layers of abstraction that can obscure the underlying prompts and responses, making them harder to debug."

These aren't edge cases. They're the defining characteristics of autonomous systems. And they demand infrastructure specifically designed to handle them.

---

## Defining the Term

An **agent harness** is the infrastructure layer that makes autonomous agents safe, observable, and accountable in production. It provides seven components, each with a clear boundary and a specific responsibility:

1. **Identity & Runtime** — Who is this agent and how does it run?
2. **Policy Engine** — What rules can it not break?
3. **Orchestration** — How do multiple agents and humans coordinate?
4. **Communication Protocol** — How do agents talk to users?
5. **Memory & Context** — What does the agent know and remember?
6. **Audit Trail** — What happened and why?
7. **Sandbox & Tooling** — Where can it safely do things?

Let's examine each one.

---

## 1. Identity & Runtime

Every agent needs an identity. Not just a name — a defined role, a set of capabilities, and a runtime environment that executes it with appropriate constraints.

**What it includes**: Agent ID, role definition, capability registry (which tools and APIs it can access), LLM configuration (model, temperature, system prompt), execution parameters (timeout, retry, concurrency limits), lifecycle management (registered → ready → executing → waiting → completed).

**What goes wrong without it**: Without clear identity, you can't assign responsibility. "Which agent made this recommendation?" becomes unanswerable. An agent designed for risk analysis might accidentally run a trade execution tool it was never supposed to access. A compliance agent might start generating investment narratives it wasn't trained for. Identity scopes what an agent *can* do; runtime controls how it *actually does it*.

**What the ecosystem says**: CrewAI explicitly models agent identity with defined roles and `SecurityConfig`. Google's ADK ties identity to auth: "The identity that a tool uses to perform actions on external systems is a crucial design consideration from a security perspective." Anthropic recommends investing as much effort in the *agent-computer interface* (ACI) as in human-computer interfaces — and clear identity is the first step.

---

## 2. Policy Engine

This is the harness in its most literal sense: deterministic rules that agents **cannot bypass**. Not prompts. Not guidelines. Code.

Policies are evaluated at four critical moments:

1. **Pre-action** — Can this agent even start this task?
2. **Post-LLM** — Did the language model output violate any rules?
3. **Pre-tool** — Is this tool call allowed for this agent?
4. **Post-tool** — Is the tool result within acceptable bounds?

Böckeler's framework gives us a sharper vocabulary for these four moments. Pre-action and pre-tool checks are **feedforward** controls — they steer the agent *before* it acts, preventing violations rather than catching them after the fact. Post-LLM and post-tool checks are **feedback** controls — they detect violations after the agent has acted. Feedforward is always preferable: a blocked trade causes no harm; a detected-but-executed insider trade does. This is the **shift-left** principle applied to agent safety — the earlier in the execution pipeline you catch a violation, the less damage it can cause.

More importantly, the policy engine is **computational regulation** — deterministic code that produces the same result every time. A SEBI concentration limit expressed as SpEL (`portfolio.sectorExposure('IT') > 0.25`) either passes or fails. There is no ambiguity. This stands in contrast to **inferential regulation** — LLM system prompts like "do not recommend trades during blackout periods." The inferential approach works most of the time, but "most of the time" is a failing grade in regulated domains. The hybrid approach is to use both: computational regulation for hard constraints (must pass), inferential regulation for soft guidance (should consider). The policy engine is where computational regulation lives.

Policies come in two flavors: **hard constraints** that block actions entirely (an insider trading window is active — no trades), and **soft constraints** that flag actions for review (equity exposure approaching 40% — flag for attention).

**What goes wrong without it**: A language model is a probabilistic system. It can hallucinate a stock recommendation. It can misinterpret "reduce exposure" as "sell everything." It can recommend a trade during a regulatory blackout period. You can add all the prompts you want saying "don't do X" — the model will almost always comply, but "almost always" is not "always." In regulated industries, even a 95% compliance rate can mean regulatory violations, fines, and loss of license.

**What the ecosystem says**: This is where the evidence is strongest. AWS Strands published benchmark data comparing different approaches to constraining agent behavior. The results were striking: ![Steering hooks vs. prompt instructions](no prompt instructions: 15.7% pass rate; simple prompt instructions: 82.5%; graph-based workflows: 80.8%; **steering hooks (deterministic code): 100%**). Their conclusion: "Steering provides just-in-time guidance to the agent at the moments that matter — rather than a 10-page instruction manual the agent has to keep in mind at all times."

Simon Willison, one of the most respected voices in AI safety, is even more blunt: *"Guardrails won't protect you... In web application security, 95% is very much a failing grade."* He endorses the approach from Google DeepMind called CaMeL — deterministic code that constrains what agents can do, not trust in LLM self-regulation.

Google's ADK implements this directly with `before_tool_callback` and `after_tool_callback` — code that intercepts every tool invocation for validation.

The policy engine is the component that turns an agent from "probably safe" into "provably compliant."

---

## 3. Orchestration

A single agent can only do so much. Real tasks require multiple agents — and humans — working together. Orchestration is how they coordinate.

**What it includes**: Task decomposition (breaking a parent task into subtasks), task assignment (matching subtasks to agents by capability), task aggregation (merging subtask results), message bus (inter-agent communication), shared context (a "blackboard" where all participants read and write), handoff protocols, and failure handling.

Consider a simple question: "Should I increase my IT sector exposure?" This decomposes into at least three parallel subtasks: a risk agent analyzing current exposure, a compliance agent checking regulations, and a research agent evaluating sector outlook. The results must be synthesized before a recommendation reaches the user. If compliance blocks the action, the other agents' work may become irrelevant. If the recommendation requires approval, it must be escalated to a human.

**What goes wrong without it**: Agents talk over each other, producing contradictory advice. Tasks fall through the cracks because "someone else was supposed to handle it." Humans are asked to approve things they don't understand because context wasn't shared. The experience for the end user is confusing, inconsistent, and slow.

**What the ecosystem says**: Harrison Chase, CEO of LangChain and creator of LangGraph, advocates for *"stateful, controllable agents over autonomous swarms."* His framework treats orchestration as explicit state machines, not free-form agent communication. Microsoft's AutoGen puts it more cautiously: *"Teams are for complex tasks that require collaboration and diverse expertise. However, they also demand more scaffolding to steer compared to single agents."* Start simple. Add complexity only when needed.

Anthropic's orchestrator-workers pattern, where a central LLM dynamically breaks down tasks and delegates to worker LLMs, is now the standard approach for complex, unpredictable subtask decomposition.

---

## 4. Communication Protocol

Agents need to talk to users. Not just through chat, but through dashboards, approval flows, progress indicators, and alerts. This is the user-facing layer — and it's more complex than it appears.

A financial dashboard needs portfolio data. A conversation needs streaming text. An approval needs an interrupt. A progress indicator needs step-by-step updates. Each of these is a different communication pattern. Traditionally, you'd build separate APIs for each: REST endpoints for data, WebSockets for chat, email for approvals, push notifications for alerts.

The AG-UI protocol — an open standard emerging in 2025 — unifies all of these into a single event stream. Streaming text via `TextMessageContent` deltas. Dashboard data via `StateSnapshot` and `StateDelta` (JSON Patch). Human approvals via `RunFinished { outcome: { type: "interrupt" } }`. Progress via `ActivitySnapshot`. Tool call visibility via `ToolCallStart/Args/End`. It all flows through one connection.

**What goes wrong without it**: You build a REST API for dashboard data, a WebSocket for chat, and a separate email flow for approvals. They drift out of sync. The dashboard shows 38% IT exposure but the agent is already recommending reducing it. The approval email gets lost. A new event type requires adding another endpoint, another client, another integration. API sprawl becomes a maintenance nightmare.

**What the ecosystem says**: The AG-UI protocol is gaining traction as the standard for agent-user interaction, with integrations from LangGraph, CrewAI, Google ADK, AWS Strands, and others. Anthropic's advice to invest as much in the ACI as in the HCI aligns perfectly — the communication protocol *is* the ACI for agent systems.

---

## 5. Memory & Context

An agent that starts from scratch every turn is fundamentally limited. It can't build on previous analysis. It can't remember that the investor prefers conservative recommendations. It can't see what other agents have already computed.

Memory comes in layers: conversation memory (recent messages), task context (what we're working on), project state (portfolio holdings, risk metrics), long-term memory (user preferences, historical analysis), and tool memory (cached computation results).

The common implementation is a "blackboard" pattern — a shared workspace where all agents in an arena can read and write. The risk agent writes risk metrics. The research agent reads them and adds market context. The compliance agent reads both and checks regulations. No agent works from stale data because the blackboard is updated in real time.

**What goes wrong without it**: An agent re-analyzes the same portfolio from scratch every session. Two agents produce contradictory recommendations because they're looking at different snapshots of the same data. A user refreshes the page and loses the entire conversation. The dashboard shows yesterday's allocation because the state update was lost.

**What the ecosystem says**: Anthropic identifies memory as one of three foundational augmentations for LLMs (alongside retrieval and tools). LangGraph provides persistent state with checkpointing — every execution step is recorded, debuggable, and resumable. Google ADK scopes each sub-agent's memory to its own session branch, preventing context leakage.

---

## 6. Audit Trail

An immutable, append-only record of every action. Not optional. Not a logging feature you add later.

**What it records**: Who (agent or human), what (action taken), when (precise timestamp), why (policy that triggered it), and the result (success, failure, blocked, flagged). Full input and output for reproducibility. Every policy evaluation — pass, fail, or soft flag.

**What goes wrong without it**: A regulator asks "why did the agent recommend this trade?" and you have no answer. An investor disputes a decision and you can't show the reasoning chain. A compliance officer needs proof that a SEBI concentration limit was checked before every recommendation — and you can't provide it. An AI safety review wants to understand agent behavior patterns — and there's nothing to analyze.

In financial services, SEBI requires seven years of records. In SOC2, every control must have evidence. The audit trail isn't just a good practice — it's a legal requirement.

**What the ecosystem says**: LangGraph includes built-in checkpointing for full audit trails. CrewAI offers output logging in structured formats. AutoGen integrates with OpenTelemetry for observability. Gartner's AI TRiSM framework (Trust, Risk, and Security Management) identifies audit trails as essential for agentic AI adoption. Forrester calls governance, compliance, and observability the three pillars for production AI.

---

## 7. Sandbox & Tooling

Agents without tools are just chatbots. Tools without safety boundaries are security incidents. The sandbox provides a controlled execution environment where agents can actually *do things* — call APIs, run calculations, access data — without putting the rest of the system at risk.

This is especially critical for financial computations. XIRR, VaR, and Monte Carlo simulations are best served by Python's numerical libraries. But running arbitrary Python code on your backend server is a security nightmare. The sandbox isolates these computations: no network access, memory limits, execution timeouts, and output size caps.

Simon Willison's "lethal trifecta" is the clearest framing of the risk: if an agent has (1) access to private data, (2) exposure to untrusted content, and (3) the ability to communicate externally, it's a security incident waiting to happen. The sandbox removes leg three — even if the agent wants to exfiltrate data, it physically cannot.

**What the ecosystem says**: Google ADK implements sandboxed code execution and VPC-SC perimeters for network-level isolation. AWS Strands provides `before_tool_call` / `after_tool_call` hooks to intercept and validate every tool invocation with deterministic code. Anthropic recommends "poka-yoke" — designing tools so they're hard to misuse.

---

## The Lethal Trifecta

Simon Willison's lethal trifecta identifies when an agent system becomes dangerous:

1. **Access to private data** (portfolio holdings, PII, financial records)
2. **Exposure to untrusted content** (market data feeds, user inputs, web scraping)
3. **The ability to communicate externally** (sending emails, making API calls, exfiltrating data)

A system with all three legs is a security incident waiting to happen. Financial services agents typically have all three — they need portfolio data (private), process market updates (untrusted), and need to communicate recommendations (external).

The harness components address each leg:

| Lethal Trifecta Leg | Harness Component |
|---|---|
| Private data access | Policy Engine (hard constraints on what agents can read/return), Audit Trail (who accessed what) |
| Untrusted content | Policy Engine (post-LLM validation), Sandbox (isolated execution) |
| External communication | Identity & Runtime (capability registry limits tool access), Sandbox (no network) |

Financial services is the ultimate stress test for this framework because it sits at the intersection of all three.

---

## Two Frameworks, One Harness

Böckeler's harness engineering article identifies six categories of harness controls for coding agents: maintainability, architecture fitness, compliance, behavior, performance, and security. These map cleanly onto our seven components, confirming that the same underlying structure applies whether you're harnessing a code-generation agent or a wealth-management agent:

| Böckeler's Category | What It Regulates | Harness Component |
|---|---|---|
| **Maintainability** | Can the system be understood, modified, and extended? | Communication Protocol (AG-UI's typed events), Orchestration (explicit state machines) |
| **Architecture Fitness** | Does the system stay within its intended structure? | Identity & Runtime (role definitions, capability boundaries) |
| **Compliance** | Does the system follow rules and regulations? | Policy Engine (computational regulation), Audit Trail (evidence) |
| **Behavior** | Does the system do what it should, avoiding what it shouldn't? | Policy Engine (feedforward + feedback), Memory & Context (shared blackboard) |
| **Performance** | Is the system fast enough, and does it stay within resource limits? | Sandbox & Tooling (timeouts, memory limits), Identity & Runtime (concurrency limits) |
| **Security** | Is the system safe from misuse and data exfiltration? | Sandbox & Tooling (network isolation), Policy Engine (access controls) |

The alignment is not coincidental. Both frameworks arise from the same insight: autonomous systems need deterministic controls at every layer, not just prompt-level instructions. Böckeler's contribution is particularly valuable in distinguishing computational from inferential regulation — the former gives you provable guarantees, the latter gives you probabilistic confidence. In regulated domains, you need both, but you lean harder on computational controls where the stakes demand it.

---

## Not All Harnesses Are Created Equal

Some components are table stakes — every production agent system needs them. Others are where differentiation lives.

**Table stakes** (every production system must have):
- Identity & Runtime: You can't run agents without knowing who they are
- Policy Engine: You can't deploy agents without rules they can't break
- Memory & Context: You can't have useful agents that forget everything
- Audit Trail: You can't meet compliance without records
- Sandbox & Tooling: You can't have agents that *do things* without safety boundaries

**Where differentiation lives**:
- **Policy domain**: What are the policies about? SEBI regulations (India), HIPAA (US healthcare), GDPR (European privacy), SOC2 (general compliance). The harness structure is the same; the policy content is domain-specific.
- **Orchestration model**: Free-form agent swarms (CrewAI hierarchical), explicit state machines (LangGraph), event-driven (AutoGen), or arena-based with shared blackboard (Nivesh). Each has tradeoffs between flexibility and control.
- **Communication protocol**: AG-UI is emerging as a standard, but many systems still use bespoke REST + WebSocket combinations. Betting on AG-UI early means leveraging ecosystem integrations (CopilotKit, LangGraph, CrewAI).

The empirical benchmark from AWS Strands is worth sitting with: **100% pass rate with deterministic steering hooks** versus 82.5% with prompt instructions alone. That 17.5 percentage point gap isn't marginal — it's the difference between a system you can deploy in production and one you can't.

---

## Why This Matters Now

Gartner has placed agentic AI at the "Peak of Inflated Expectations." They warn about "agentic AI washing" — vendors claiming agent capabilities without the orchestration, guardrails, or audit trails that make them production-ready. Forrester predicts agents will become the primary interface for enterprise applications by 2027, but identifies orchestration layers as the critical missing piece.

The frameworks are converging on the same principles. Anthropic says keep it simple and add complexity only when needed. Chase says make it controllable. Willison says don't trust LLM guardrails alone — use deterministic code. AWS Strands shows that deterministic steering beats prompt-only by 17.5 points. Google says build production agents, not prototypes. IBM says flexibility without reliability is risk; reliability without flexibility is stagnation. Böckeler gives us the vocabulary: computational regulation for guarantees, inferential for guidance, feedforward to prevent, feedback to detect.

They're all describing different facets of the same thing: an agent harness.

The framework exists. The components are understood. The question is: which domains will force the harness to grow up fastest? Which problems are hard enough — regulated enough, consequential enough, auditable enough — to demand all seven components from day one?

Financial services, with its SEBI regulations, audit requirements, and fiduciary duties, is one such domain. That's where we're building.

*In the next post, we'll explore why financial services in India specifically demands all seven components — and what that teaches us about building harnesses for any regulated domain.*

---

*This is the first post in a series about building Nivesh, an agent harness for collaborative wealth management. [Read the requirements](https://github.com/satyanweshi/nivesh/blob/main/REQUIREMENTS.md) or [check out the project](https://github.com/satyanweshi/nivesh).*