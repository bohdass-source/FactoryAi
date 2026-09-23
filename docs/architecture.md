# FactoryAI Architecture

## Shape

FactoryAI is a modular monolith: Next.js frontend, FastAPI backend, and PostgreSQL 16 with pgvector. Modules have explicit boundaries, but deployment remains simple until real load justifies a split.

```mermaid
flowchart LR
  Browser --> Next[Next.js App Router]
  Next --> API[FastAPI /api/v1]
  API --> Auth[httpOnly JWT cookie]
  API --> Services[Domain services]
  Services --> Repos[Repositories]
  Repos --> DB[(PostgreSQL 16 + pgvector)]
  API --> Docs[PDF pipeline / BackgroundTask]
  Docs --> DB
  API --> Graph[LangGraph orchestration]
  Graph --> RAG[RAG / pgvector retriever]
  Graph --> SQL[Approved read-only SQL tools]
  Graph --> Agent[Fixed Maintenance Agent]
  Graph --> LLM[OpenAI-compatible LLM / embeddings]
  API -. optional critical-ticket webhook .-> N8N[n8n]
```

## Backend boundaries

`api` owns HTTP contracts and dependencies. `schemas` owns Pydantic validation. `services` owns business rules. `repositories` owns database access. `models` owns SQLAlchemy mappings. `ai` owns prompts, tools, retrieval, and graphs. `workers` owns document processing. `core` owns settings, security, logging, and errors.

Routes do not contain SQL or business logic. LLM calls are only made from `ai`. AI tools are read-only and schema-bound.

## Core flows

Auth: register -> password hash -> user row; login -> JWT in an httpOnly cookie; protected route -> current-user dependency. Bearer compatibility remains available for API clients.

Documents: multipart PDF -> magic-byte and size validation (25 MB maximum) -> document row -> `BackgroundTasks` processing -> `pypdf` extraction -> clean/chunk -> embeddings -> PostgreSQL/pgvector chunks -> ready. Upload binaries live in the Docker `uploads_data` volume, not PostgreSQL. Any failure records `failed` and an error message.

AI: question -> fixed LangGraph Router -> RAG, DATABASE, HYBRID, or fallback -> retrieve owner-scoped documents and/or execute approved read-only SQL tools -> compose evidence -> generate answer with sources -> persist conversation/message. The separate Maintenance Agent is a fixed read-only evidence workflow over machine history, failures, tickets, and documentation. `AI_PROVIDER=external` is the default OpenAI-compatible provider mode; explicit `AI_PROVIDER=demo` provides deterministic offline chat and embeddings for local development and portfolio demonstrations while retaining the same graph, tools, retrieval, and persistence flows.

Delivery: Docker Compose manages PostgreSQL, Alembic migration, API, frontend, and optional n8n. GitHub Actions independently verifies PostgreSQL/pgvector migrations, pytest/coverage, frontend lint, typecheck, and production build.

## API namespaces

`/health`, `/api/v1/auth`, `/api/v1/machines`, `/api/v1/failures`, `/api/v1/maintenance`, `/api/v1/documents`, `/api/v1/ai`, and `/api/v1/analytics`.

## Delivery order

Phase 0 product contract; Phase 1 architecture; Phase 2 monorepo; Phase 3 schema and migrations; Phase 4 FastAPI foundation; Phase 5-8 auth, machines, maintenance, and seeds; Phase 9-13 frontend; Phase 14-18 documents and RAG; Phase 19-23 AI; Phase 24-26 analytics and automation; Phase 27-32 production hardening; Phase 33-37 diagrams, screenshots, README, review, and quality gate.
