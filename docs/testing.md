# FactoryAI Testing Guide

## Backend

Backend tests use deterministic unit tests plus real PostgreSQL/pgvector integration fixtures. Integration tests require an isolated `FACTORYAI_TEST_DATABASE_URL`; they create and drop a unique database and never use the development database.

```bash
cd apps/api
FACTORYAI_TEST_DATABASE_URL=postgresql+asyncpg://factoryai:factoryai@localhost:55432/factoryai python -m pytest -q
FACTORYAI_TEST_DATABASE_URL=postgresql+asyncpg://factoryai:factoryai@localhost:55432/factoryai python -m pytest --cov=app --cov-report=term-missing -q
python -m compileall -q app alembic tests
```

AI tests use fake router/LLM/embedding functions. Embeddings, LLM providers, and n8n are not called over the public internet.

For an offline local application demo, set `AI_PROVIDER=demo` in ignored `.env` and restart the API. Demo mode uses deterministic local chat/embeddings while retaining the real LangGraph router, approved SQL tools, PostgreSQL/pgvector retrieval, document processing, and conversation persistence. `AI_PROVIDER=external` remains the default and requires `LLM_API_KEY`; it never falls back to demo mode.

## Phase 29 Gap Matrix

| Area | Current evidence | Remaining gap and reason |
| --- | --- | --- |
| Auth, ownership, migrations | PostgreSQL integration tests | Core boundary behavior covered; provider-independent error envelopes are covered through API assertions. |
| RAG, router graph, maintenance agent | Deterministic fake AI tests | Provider adapters remain uncalled by design; no real credentials are used. |
| AI tools and read-only SQL | Unit tests plus PostgreSQL integration tests | Main safety invariants are covered; remaining branches are bounded validation variants. |
| Analytics and assistant persistence | PostgreSQL integration tests | Empty-period and ownership behavior are covered; aggregate edge cases remain low risk. |
| Machines and maintenance API | Existing API surface, browser route smoke tests | Coverage is lower (`25%` and `32%`) because CRUD/error permutations are not all represented; these are the next targeted backend additions. |
| Document worker and provider adapters | Pipeline/unit tests with fakes | Worker failure/retry branches and real embedding/LLM adapters are intentionally excluded from network tests. |
| Frontend | Node 20 typecheck, lint, build, Playwright smoke | No unit-test framework existed; a large React test stack was not justified for this phase. |

## Frontend

```bash
cd apps/web
npm install
npm run lint
npm run typecheck
npm run build
```

The production frontend build is also validated inside the Node 20 Docker image.

## GitHub Actions CI

`.github/workflows/ci.yml` runs independently on pushes, pull requests, and manual dispatch. The backend job starts disposable PostgreSQL 16 with pgvector, verifies the extension, applies clean Alembic migrations, runs the full PostgreSQL integration suite, and uploads `coverage.xml`. The frontend job uses Node 20 and `npm ci`, then runs lint, typecheck, and the production build.

The workflow intentionally has no deployment, registry publishing, security scanning, real credentials, or real AI provider calls. Playwright remains a local smoke gate in Phase 29 because the current suite requires a full application stack and browser OS dependencies; it is not coupled to the backend/frontend CI gates.

## Browser smoke tests

The Phase 29 Playwright smoke suite targets the running local Compose stack. It covers registration/login, machines, documents, assistant rendering, and analytics period selection. Each run registers a disposable user and does not call the AI provider.

```bash
cd apps/web
npx playwright install --with-deps chromium
PLAYWRIGHT_BASE_URL=http://localhost:3000 npm run test:e2e
```
