import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.ai.tools import execute_tool
from app.db.base import Failure, Machine, MachineStatus, MaintenanceTicket, Severity, TicketStatus


def test_tools_use_real_postgresql_data(db_engine) -> None:
    async def scenario() -> None:
        factory = async_sessionmaker(db_engine, expire_on_commit=False)
        async with factory() as session:
            machine = Machine(machine_code="M-102", name="Demo Motor", machine_type="cnc_mill", manufacturer="FactoryAI", model="NX-102", location="Hall 1", status=MachineStatus.ACTIVE)
            other_machine = Machine(machine_code="M-103", name="Other Machine", machine_type="pump", manufacturer="FactoryAI", model="NX-103", location="Hall 1", status=MachineStatus.ACTIVE)
            session.add_all([machine, other_machine])
            await session.flush()
            now = datetime.now(timezone.utc)
            session.add_all([Failure(machine_id=machine.id, title=f"Motor overheating {index}", description="Motor temperature exceeded threshold", failure_type="motor", severity=Severity.HIGH, detected_at=now - timedelta(days=index)) for index in (1, 2, 3)])
            session.add(Failure(machine_id=other_machine.id, title="Single motor event", description="One event", failure_type="motor", severity=Severity.LOW, detected_at=now - timedelta(days=1)))
            session.add_all([
                MaintenanceTicket(machine_id=machine.id, title="Critical open", description="Inspect motor", priority=Severity.CRITICAL, status=TicketStatus.OPEN, created_at=now),
                MaintenanceTicket(machine_id=machine.id, title="Resolved old", description="Done", priority=Severity.CRITICAL, status=TicketStatus.RESOLVED, created_at=now),
            ])
            await session.commit()
            before = (await session.scalar(select(func.count(Machine.id))), await session.scalar(select(func.count(Failure.id))), await session.scalar(select(func.count(MaintenanceTicket.id))))

            machine_result = await execute_tool(session, "get_machine", {"machine_code": "M-102"})
            repeated = await execute_tool(session, "get_repeated_failures", {"failure_type": "motor", "days": 365, "minimum_occurrences": 2})
            failures = await execute_tool(session, "list_machine_failures", {"machine_code": "M-102", "failure_type": "motor", "limit": 20})
            open_tickets = await execute_tool(session, "get_open_tickets", {"machine_id": machine.id})
            critical = await execute_tool(session, "get_critical_tickets", {})
            statistics = await execute_tool(session, "get_failure_statistics", {"days": 365, "machine_code": "M-102", "failure_type": "motor"})

            assert machine_result["data"][0]["machine_code"] == "M-102"
            assert repeated["data"][0]["occurrences"] == 3
            assert {row["machine_code"] for row in repeated["data"]} == {"M-102"}
            assert failures["count"] == 3
            assert open_tickets["count"] == 1
            assert critical["count"] == 1
            assert statistics["data"][0]["total_failures"] == 3
            assert isinstance(failures["data"][0]["detected_at"], str)
            after = (await session.scalar(select(func.count(Machine.id))), await session.scalar(select(func.count(Failure.id))), await session.scalar(select(func.count(MaintenanceTicket.id))))
            assert after == before
            assert await session.scalar(select(Machine.machine_code).where(Machine.machine_code == "M-102")) == "M-102"

    asyncio.run(scenario())
