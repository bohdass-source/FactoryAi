# FactoryAI

FactoryAI is an advisory maintenance platform for industrial teams. It combines machine operations, failures, maintenance tickets, technical documents, SQL-backed analytics, and controlled AI assistance in one modular monolith.

## Architecture

```text
Browser -> Next.js -> FastAPI -> PostgreSQL + pgvector
						 |-> document pipeline (PDF -> chunks -> embeddings)
						 |-> read-only AI tools / RAG / maintenance agent
						 |-> optional n8n critical-ticket webhook
```

The product contract is in [docs/product-spec.md](docs/product-spec.md), boundaries and flows are in [docs/architecture.md](docs/architecture.md), and implementation order is in [docs/roadmap.md](docs/roadmap.md).

## Implemented capabilities

- JWT registration, login, protected routes, and bcrypt password hashing.
- Machine CRUD with search, filters, pagination, and status lifecycle.
- Failures, technicians, maintenance tickets, validation, filtering, sorting, and resolve timestamps.
- PostgreSQL migrations with pgvector extension and deterministic seed data.
- PDF upload validation, persistent storage, page-aware extraction, cleaning, chunking, and processing states.
- Dashboard and analytics SQL aggregations.
- Eight bounded, read-only SQL AI tools.
- Persisted AI conversations and a read-only maintenance recommendation endpoint.
- Optional n8n notification for critical tickets.
- Next.js pages for login, registration, dashboard, machines, maintenance, documents, analytics, and assistant.

## Quick start with Docker

```bash
cp .env.example .env
docker compose up --build
docker compose exec api python -m app.seed
```

Open `http://localhost:3000`. API documentation is available at `http://localhost:8000/docs` and health is at `http://localhost:8000/health`.

When port `5432` is already occupied, set `POSTGRES_PORT=55432` in `.env`; the internal database URL remains unchanged for Compose networking.

Demo users use the password from `SEED_DEMO_PASSWORD` or the seed default. Set it explicitly for a shared environment.

## Local backend checks

```bash
cd apps/api
python3 -m pip install -e '.[dev]'
python3 -m alembic upgrade head
python3 -m pytest -q
```

## API areas

| Area | Endpoints |
|---|---|
| Auth | `/api/v1/auth/register`, `/auth/login`, `/auth/me` |
| Machines | `/api/v1/machines` |
| Maintenance | `/api/v1/failures`, `/api/v1/maintenance`, `/api/v1/technicians` |
| Documents | `/api/v1/documents` |
| Analytics | `/api/v1/analytics/dashboard` and metric endpoints |
| AI | `/api/v1/ai/conversations`, `/api/v1/ai/agent/maintenance` |

## Environment

Copy `.env.example` to `.env`. Never commit `.env`, API keys, database passwords, uploads, or pgdata. LLM and n8n settings are optional for deterministic backend and database workflows.

## Current limitations

The vector column and retrieval code are present, but external embeddings and LLM responses require `LLM_API_KEY`. Frontend production build requires Node.js/npm. Full browser E2E coverage and generated portfolio screenshots remain follow-up quality-gate work.
