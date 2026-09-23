import asyncio

from sqlalchemy import inspect, text


def test_postgresql_schema_is_complete(test_database_url, db_engine) -> None:
    _ = test_database_url
    async def check() -> None:
        async with db_engine.connect() as connection:
            tables = await connection.run_sync(lambda sync: set(inspect(sync).get_table_names()))
            types = await connection.execute(text("SELECT typname FROM pg_type WHERE typname IN ('machine_status', 'severity', 'ticket_priority', 'ticket_status', 'document_status')"))
            extension = await connection.scalar(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
            columns = await connection.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='document_chunks' AND column_name='embedding'"))
            indexes = await connection.execute(text("SELECT indexname FROM pg_indexes WHERE tablename IN ('machines', 'failures', 'maintenance_tickets', 'documents')"))
            constraints = await connection.execute(text("SELECT constraint_name FROM information_schema.table_constraints WHERE constraint_type IN ('FOREIGN KEY', 'UNIQUE')"))
            assert {"users", "machines", "failures", "maintenance_tickets", "documents", "document_chunks", "technicians", "ai_conversations", "ai_messages"} <= tables
            assert len(types.fetchall()) == 5
            assert extension == 1
            assert columns.fetchone() is not None
            assert indexes.fetchall()
            assert constraints.fetchall()

    asyncio.run(check())


def test_upgrade_downgrade_upgrade_is_reproducible(test_database_url) -> None:
    # The session fixture already upgraded. Exercise the full cycle explicitly.
    from conftest import _alembic

    _alembic(test_database_url, "downgrade base")
    _alembic(test_database_url, "upgrade head")
