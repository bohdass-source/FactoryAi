import asyncio
import os
import subprocess
import sys
from collections.abc import AsyncIterator, Iterator
from uuid import uuid4

import asyncpg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.deps import get_db
from app.main import app


def _require_test_url() -> str:
    value = os.getenv("FACTORYAI_TEST_DATABASE_URL")
    if not value:
        pytest.skip("FACTORYAI_TEST_DATABASE_URL is required for PostgreSQL integration tests")
    return value


async def _create_database(url: str, database: str) -> None:
    parsed = make_url(url)
    connection = await asyncpg.connect(host=parsed.host, port=parsed.port or 5432, user=parsed.username, password=parsed.password, database="postgres")
    try:
        await connection.execute(f'CREATE DATABASE "{database}"')
    finally:
        await connection.close()


async def _drop_database(url: str, database: str) -> None:
    parsed = make_url(url)
    connection = await asyncpg.connect(host=parsed.host, port=parsed.port or 5432, user=parsed.username, password=parsed.password, database="postgres")
    try:
        await connection.execute(f'DROP DATABASE IF EXISTS "{database}" WITH (FORCE)')
    finally:
        await connection.close()


def _alembic(url: str, command: str) -> None:
    environment = os.environ | {"DATABASE_URL": url}
    subprocess.run([sys.executable, "-m", "alembic", *command.split()], cwd=os.path.dirname(os.path.dirname(os.path.dirname(__file__))), env=environment, check=True)


@pytest.fixture(scope="session")
def test_database_url() -> Iterator[str]:
    template = _require_test_url()
    parsed = make_url(template)
    database = f"factoryai_test_{uuid4().hex[:10]}"
    url = parsed.set(database=database).render_as_string(hide_password=False)
    asyncio.run(_create_database(template, database))
    _alembic(url, "upgrade head")
    yield url
    _alembic(url, "downgrade base")
    asyncio.run(_drop_database(template, database))


@pytest.fixture(scope="session")
def db_engine(test_database_url: str):
    engine = create_async_engine(test_database_url, pool_pre_ping=True, poolclass=NullPool)
    yield engine
    asyncio.run(engine.dispose())


@pytest.fixture(scope="session")
def client(db_engine) -> Iterator[TestClient]:
    session_factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_db, None)
