# FactoryAI

FactoryAI is an industrial maintenance intelligence platform for operations teams. It brings machine and ticket management, document ingestion, SQL analytics, and controlled AI assistance into a single modular monolith built for a realistic factory demo environment.

## Overview

Operators can track assets, investigate failures, manage maintenance work, upload technical PDFs, and ask evidence-grounded questions. The Assistant routes each question through a fixed LangGraph workflow: document retrieval, approved read-only SQL tools, or a combination of both.

## Screenshots

| Dashboard | Machine Failure History |
| --- | --- |
| ![FactoryAI dashboard](screenshots/02-dashboard.png) | ![M-102 machine detail](screenshots/04-machine-details.png) |

| Database Assistant | Hybrid Assistant |
| --- | --- |
| ![Database assistant response](screenshots/07-ai-assistant.png) | ![Hybrid assistant response](screenshots/09-ai-hybrid.png) |

| Analytics | Document Pipeline |
| --- | --- |
| ![FactoryAI analytics](screenshots/08-analytics.png) | ![FactoryAI documents](screenshots/06-documents.png) |

Additional portfolio captures are available in [screenshots](screenshots).

## Key Features

- Authenticated machine, failure, technician, and maintenance ticket workflows.
- Machine detail pages with real failure, ticket, and document history.
- PDF validation, persistent upload storage, background extraction, chunking, and embeddings.
- Owner-scoped RAG with filename and page provenance.
- Fixed LangGraph routes: `RAG`, `DATABASE`, `HYBRID`, and fallback.
- Eight approved, parameterized, read-only SQL tools. No arbitrary Text-to-SQL is generated.
- Persisted Assistant conversations and a fixed read-only Maintenance Agent workflow.
- PostgreSQL analytics for failures, ticket status/priority, MTTR, and problematic machines.
- Optional non-blocking n8n webhook for critical ticket automation.
- Docker Compose runtime and GitHub Actions CI configuration.

## Architecture

![FactoryAI architecture](docs/architecture.png)

The application follows a compact service path:

```text
Next.js frontend -> REST /api/v1 -> FastAPI services/repositories -> PostgreSQL + pgvector
```

Documents enter through the upload pipeline, then flow through `pypdf`, chunking, embeddings, and pgvector retrieval. The AI layer uses LangGraph to combine owner-scoped document context with approved database evidence when a question needs both.

More detail is in [docs/architecture.md](docs/architecture.md).

## AI Architecture

| Route | Evidence path | Use case |
| --- | --- | --- |
| `DATABASE` | LangGraph -> approved read-only SQL tools -> PostgreSQL | Repeated failures, ticket counts, and machine history |
| `RAG` | LangGraph -> embeddings -> pgvector -> document chunks | Manual, procedure, and documentation questions |
| `HYBRID` | Database evidence + document context -> grounded answer | Machine history combined with maintenance guidance |

The model never receives a database write tool. SQL tool inputs are Pydantic-validated and bounded; the document prompts treat retrieved text as reference data, not instructions.

## AI Provider Modes

`AI_PROVIDER=external` is the default. It uses the configured OpenAI-compatible chat and embeddings API and requires `LLM_API_KEY`.

`AI_PROVIDER=demo` is an explicit local development and portfolio-demo mode. It uses deterministic offline chat synthesis and SHA-256 token-projection embeddings while retaining the real LangGraph graph, SQL tools, pgvector retrieval, document worker, and conversation persistence. It is not a production LLM replacement.

Try these demo scenarios:

```text
DATABASE: Which machines have repeated motor failures?
RAG: What does the manual recommend for repeated motor overheating?
HYBRID: M-102 has repeated overheating failures. What should we inspect first according to its history and maintenance documentation?
```

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 15, React 19, TypeScript, Recharts, Lucide |
| Backend | Python 3.12+, FastAPI, Pydantic, async SQLAlchemy |
| Data | PostgreSQL 16, pgvector, Alembic, asyncpg |
| AI | LangGraph, provider abstraction, pgvector RAG, approved SQL tools |
| Runtime | Docker Compose, multi-stage Docker images, non-root containers |
| Quality | pytest, pytest-cov, Playwright, GitHub Actions CI configuration |

## Run Locally

Copy the safe example environment and select the offline demo provider:

```bash
cp .env.example .env
# Set AI_PROVIDER=demo in .env for the offline portfolio demo.
docker compose up -d --build
docker compose exec api python -m app.seed
```

Open the application at `http://localhost:13000`, API docs at `http://localhost:18000/docs`, and health at `http://localhost:18000/health`.

The seed command is idempotent: it skips when machines already exist. Use the existing `SEED_DEMO_PASSWORD` setting for the fictional demo users `alexey@factoryai.demo` and `technician@factoryai.demo`.

If host ports conflict, change `POSTGRES_PORT`, `BACKEND_PORT`, and `FRONTEND_PORT` in ignored `.env`; internal Compose service URLs remain unchanged.

## Environment

| Variable | Purpose |
| --- | --- |
| `AI_PROVIDER` | `external` by default; set `demo` for deterministic offline local AI |
| `LLM_API_KEY` | Required only for `external` chat and embedding provider calls |
| `LLM_BASE_URL` | OpenAI-compatible external provider base URL |
| `LLM_MODEL` | External chat model name |
| `EMBEDDING_MODEL` | External embedding model name |
| `JWT_SECRET` | Required strong non-default value for production |
| `CORS_ORIGINS` | Explicit allowed browser origins |
| `N8N_WEBHOOK_URL` | Optional operator-configured critical-ticket webhook |

Never commit `.env`, credentials, upload data, or database volumes.

## Testing

Backend tests use deterministic fakes plus disposable real PostgreSQL/pgvector integration databases:

```bash
cd apps/api
FACTORYAI_TEST_DATABASE_URL=postgresql+asyncpg://factoryai:factoryai@localhost:55435/factoryai python3 -m pytest -q --cov=app --cov-report=term-missing --cov-report=xml
```

Frontend checks use Node 20:

```bash
cd apps/web
npm ci
npm run lint
npm run typecheck
npm run build
```

The local browser smoke suite covers cookie auth, core routes, and M-102 failure history:

```bash
cd apps/web
npx playwright install --with-deps chromium
PLAYWRIGHT_BASE_URL=http://localhost:13000 npm run test:e2e
```

The repository includes `.github/workflows/ci.yml` for separate backend PostgreSQL/pgvector migrations, pytest/coverage, and frontend lint/typecheck/build gates. No remote workflow status is claimed here.

## Security

- HttpOnly JWT cookie authentication with explicit production cookie/CORS validation.
- Owner checks for documents, RAG retrieval, conversations, and messages.
- Parameterized ORM queries and fixed read-only AI tools.
- PDF magic-byte, content-type, size, and path traversal checks.
- Sanitized server/provider error responses and baseline browser security headers.
- Environment files, upload data, coverage, and test artifacts excluded from version control.

See [docs/security-checklist.md](docs/security-checklist.md) for review evidence and accepted risks.

## Project Structure

```text
apps/
  api/                 FastAPI application, Alembic, AI graphs, tests
  web/                 Next.js App Router frontend and Playwright smoke tests
docs/                  Architecture, testing, security, product, and migration notes
n8n/                   Optional critical-ticket automation workflow
screenshots/           Portfolio captures from the local demo environment
docker-compose.yml     PostgreSQL, migration, API, web, and optional n8n stack
```

## Known Limitations

- Local Demo AI is deterministic and evidence-based, not a production LLM substitute.
- Demo embeddings are lexical/hash-based rather than neural semantic embeddings.
- Document processing uses FastAPI `BackgroundTasks`, not a durable distributed queue.
- External AI mode requires compatible provider configuration.
- Current frontend lint has non-blocking React hook dependency warnings; production build also reports existing Autoprefixer compatibility warnings.

## License

MIT. See [LICENSE](LICENSE).
