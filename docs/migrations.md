# FactoryAI Migration Policy

## Rules

- Every schema change is a new Alembic revision. Never edit a revision that has been applied outside a disposable local database.
- Keep the revision chain linear unless a real parallel-development need requires a branch.
- Define `downgrade()` when reversal is safe. Shared PostgreSQL extensions are not removed by application downgrades.
- Keep application metadata discovery in `alembic/env.py`; revisions must not depend on request-time settings or application services.
- Create PostgreSQL extensions before objects that depend on them.
- Use PostgreSQL types and constraints explicitly in new revisions. Do not use SQLite as a migration substitute.

## Current baseline

`0001_initial_schema` is the repository's bootstrap baseline. It creates the pgvector extension and creates the current metadata on an empty database. It is treated as immutable from this point forward. New changes must use explicit follow-up revisions; the baseline should be replaced with an explicit hand-written migration only before this history is published to a shared environment.

## Commands

Run from `apps/api` with `DATABASE_URL` pointing at an isolated PostgreSQL database:

```bash
python -m alembic current
python -m alembic heads
python -m alembic history
python -m alembic upgrade head
python -m alembic downgrade base
```

The integration test harness creates a disposable database, runs `upgrade -> downgrade -> upgrade`, inspects PostgreSQL tables/types/indexes/constraints, and drops the database after the test session.
