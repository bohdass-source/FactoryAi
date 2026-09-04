# FactoryAI Architecture

## Shape

FactoryAI is a modular monolith: Next.js frontend, FastAPI backend, and PostgreSQL 16 with pgvector. Modules have explicit boundaries, but deployment remains simple until real load justifies a split.

```mermaid
flowchart LR
  Browser --> Next[Next.js App Router]
  Next --> API[FastAPI /api/v1]
  API --> Services[Domain services]
  Services --> Repos[Repositories]
  Repos --> DB[(PostgreSQL 16 + pgvector)]
  API --> Docs[Document pipeline]
  Docs --> DB
  API --> Graph[LangGraph router]
  Graph --> RAG[RAG retriever]
  Graph --> SQL[Allow-listed SQL tools]
  Graph --> LLM[LLM provider]
  API -. critical-ticket webhook .-> N8N[n8n]
```

## Backend boundaries

`api` owns HTTP contracts and dependencies. `schemas` owns Pydantic validation. `services` owns business rules. `repositories` owns database access. `models` owns SQLAlchemy mappings. `ai` owns prompts, tools, retrieval, and graphs. `workers` owns document processing. `core` owns settings, security, logging, and errors.

Routes do not contain SQL or business logic. LLM calls are only made from `ai`. AI tools are read-only and schema-bound.

## Core flows

Auth: register -> password hash -> user row; login -> JWT; protected route -> bearer token -> current-user dependency.

Documents: multipart PDF -> magic-byte and size validation -> document row -> background processing -> extract -> clean -> chunk -> embed -> chunks -> ready. Any failure records `failed` and an error message.

AI: question -> classify route -> retrieve documents and/or execute an allow-listed read-only tool -> compose context -> generate answer with sources -> persist conversation/message.

## API namespaces

`/health`, `/api/v1/auth`, `/api/v1/machines`, `/api/v1/failures`, `/api/v1/maintenance`, `/api/v1/documents`, `/api/v1/ai`, and `/api/v1/analytics`.

## Delivery order

Phase 0 product contract; Phase 1 architecture; Phase 2 monorepo; Phase 3 schema and migrations; Phase 4 FastAPI foundation; Phase 5-8 auth, machines, maintenance, and seeds; Phase 9-13 frontend; Phase 14-18 documents and RAG; Phase 19-23 AI; Phase 24-26 analytics and automation; Phase 27-32 production hardening; Phase 33-37 diagrams, screenshots, README, review, and quality gate.
