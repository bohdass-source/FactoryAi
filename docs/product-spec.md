# FactoryAI Product Specification

Version: 1.0 (MVP)
Status: Approved for development

## 1. Goal and users

FactoryAI is a modular-monolith SaaS platform for industrial maintenance teams. It combines machine records, failures, maintenance tickets, technical PDFs, analytics, and an advisory AI assistant.

Primary user: Alexey, a fictional plant service manager responsible for 24 machines and four technicians. Technicians use assigned tickets and machine history. Technical leadership uses the dashboard and analytics.

## 2. MVP use cases

### Operational

- Register, log in, log out, and protect application routes with JWT.
- CRUD machines with search, status/type filters, and pagination.
- Record failures with severity and machine history.
- Create and manage maintenance tickets, priorities, statuses, technicians, and failure links.
- Upload validated PDF manuals, process them, and expose processing status.
- Show dashboard KPIs and SQL-backed analytics.

### AI

- RAG answers questions about manuals and returns document/page sources.
- Controlled, read-only SQL tools answer questions about operational data.
- Hybrid questions combine machine history and document retrieval.
- The maintenance agent returns advisory evidence, actions, priority, and sources.
- Conversations and messages are persisted.

## 3. Scope boundaries

In scope: PostgreSQL 16 with pgvector, FastAPI, Next.js, Alembic migrations, PDF extraction/chunking/embeddings, LangGraph routing, controlled tools, Docker Compose, CI, tests, and one n8n critical-ticket webhook.

Out of scope: multi-tenancy, billing, mobile applications, PLC/SCADA/IoT integrations, autonomous equipment control, arbitrary LLM SQL, LLM write access, and fine-grained RBAC beyond authenticated users and roles.

AI is advisory only. It never changes machine state, creates tickets autonomously, or executes arbitrary SQL.

## 4. Entities and relationships

- `User`: account, password hash, role.
- `Machine`: equipment identity, location, lifecycle status.
- `Technician`: maintenance worker and specialization.
- `Failure`: machine failure with severity and resolution timestamps.
- `MaintenanceTicket`: machine work item, optionally linked to a failure and technician.
- `Document`: PDF metadata and processing lifecycle, optionally linked to a machine.
- `DocumentChunk`: extracted text, page metadata, and pgvector embedding.
- `AIConversation`: user-owned conversation.
- `AIMessage`: conversation message, sources, tools, latency, and model metadata.

Relationships: Machine 1:N Failure, Ticket, Document; Failure 1:N Ticket; Technician 1:N Ticket; Document 1:N DocumentChunk; User 1:N AIConversation 1:N AIMessage.

Required constraints: unique machine code, foreign keys, enum checks, indexes for foreign keys/status/priority/timestamps, and vector similarity indexing when the production database supports it.

## 5. Acceptance criteria

- Auth hashes passwords, returns JWTs, and rejects protected requests without a token.
- Machine code is unique; machine search, filtering, pagination, and CRUD work.
- Failures and tickets validate machine, failure, technician, status, and priority references.
- Only bounded PDF uploads are accepted; processing moves from uploaded to processing to ready or failed.
- Ready chunks participate in retrieval; RAG answers include sources or explicitly state that no document context was found.
- AI questions route to RAG, DATABASE, or HYBRID; SQL access is allow-listed and read-only.
- Analytics are calculated by backend SQL aggregations and rendered as real charts.
- Docker Compose starts frontend, backend, and PostgreSQL; `/health` responds.
- Backend tests, frontend typecheck/build, and CI are green; secrets are excluded from git.

## 6. Demonstration script

1. Log in and open the dashboard with real KPIs.
2. Open machine M-102 and inspect repeated motor failures.
3. Upload `Motor Maintenance Manual.pdf` and wait for `ready`.
4. Ask which machines have repeated motor failures and receive a database-backed answer.
5. Ask what the manual recommends for repeated overheating and receive RAG sources.
6. Ask what to inspect first on M-102 and receive a hybrid advisory recommendation.
