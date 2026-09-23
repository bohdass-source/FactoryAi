import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.base import Failure, Machine, MachineStatus, MaintenanceTicket, Severity, TicketStatus


def test_analytics_real_postgresql_aggregations(client, db_engine) -> None:
    async def seed():
        factory = async_sessionmaker(db_engine, expire_on_commit=False)
        async with factory() as session:
            now = datetime.now(timezone.utc)
            m101 = Machine(machine_code="A-101", name="Analytics 101", machine_type="pump", manufacturer="FactoryAI", model="A101", location="Hall 1", status=MachineStatus.ACTIVE)
            m102 = Machine(machine_code="A-102", name="Analytics 102", machine_type="cnc_mill", manufacturer="FactoryAI", model="A102", location="Hall 1", status=MachineStatus.ACTIVE)
            session.add_all([m101, m102])
            await session.flush()
            session.add_all([
                Failure(machine_id=m102.id, title="Motor 1", description="", failure_type="motor", severity=Severity.HIGH, detected_at=now - timedelta(days=5), resolved_at=now - timedelta(days=5) + timedelta(hours=2)),
                Failure(machine_id=m102.id, title="Motor 2", description="", failure_type="motor", severity=Severity.CRITICAL, detected_at=now - timedelta(days=10), resolved_at=now - timedelta(days=10) + timedelta(hours=4)),
                Failure(machine_id=m101.id, title="Hydraulic", description="", failure_type="hydraulic", severity=Severity.MEDIUM, detected_at=now - timedelta(days=20), resolved_at=now - timedelta(days=20) + timedelta(hours=6)),
                Failure(machine_id=m101.id, title="Old", description="", failure_type="motor", severity=Severity.LOW, detected_at=now - timedelta(days=500)),
            ])
            session.add_all([
                MaintenanceTicket(machine_id=m102.id, title="Open critical", description="", priority=Severity.CRITICAL, status=TicketStatus.OPEN, created_at=now - timedelta(days=4)),
                MaintenanceTicket(machine_id=m101.id, title="Resolved", description="", priority=Severity.HIGH, status=TicketStatus.RESOLVED, created_at=now - timedelta(days=8)),
                MaintenanceTicket(machine_id=m101.id, title="Old open", description="", priority=Severity.LOW, status=TicketStatus.OPEN, created_at=now - timedelta(days=500)),
            ])
            await session.commit()

    asyncio.run(seed())
    response = client.post("/api/v1/auth/register", json={"email": "analytics@factoryai.example", "full_name": "Analytics User", "password": "factoryai-test-password"})
    assert response.status_code == 201
    assert client.post("/api/v1/auth/login", data={"username": "analytics@factoryai.example", "password": "factoryai-test-password"}).status_code == 200

    by_machine = client.get("/api/v1/analytics/failures-by-machine?days=90&limit=10")
    by_type = client.get("/api/v1/analytics/failures-by-type?days=90")
    by_status = client.get("/api/v1/analytics/tickets-by-status?days=90")
    mttr = client.get("/api/v1/analytics/mttr?days=90")
    problematic = client.get("/api/v1/analytics/problematic-machines?days=90&limit=10")
    dashboard = client.get("/api/v1/analytics/dashboard")

    assert by_machine.status_code == by_type.status_code == by_status.status_code == mttr.status_code == problematic.status_code == dashboard.status_code == 200
    a102 = next(item for item in by_machine.json() if item["machine_code"] == "A-102")
    assert a102["failure_count"] == 2
    by_type_map = {item["failure_type"]: item["count"] for item in by_type.json()}
    assert by_type_map["motor"] >= 2
    assert by_type_map["hydraulic"] >= 1
    by_status_map = {item["status"]: item["count"] for item in by_status.json()}
    assert by_status_map["open"] >= 1
    assert by_status_map["resolved"] >= 1
    assert mttr.json()["resolved_count"] >= 3
    assert mttr.json()["average_hours"] > 0
    a102_problem = next(item for item in problematic.json() if item["machine_code"] == "A-102")
    assert a102_problem["critical_count"] == 1
    async def direct_counts():
        factory = async_sessionmaker(db_engine, expire_on_commit=False)
        async with factory() as session:
            return (
                await session.scalar(select(func.count(Machine.id))),
                await session.scalar(
                    select(func.count(Machine.id)).where(
                        Machine.status == MachineStatus.ACTIVE
                    )
                ),
                await session.scalar(
                    select(func.count(Machine.id)).where(
                        Machine.status == MachineStatus.OFFLINE
                    )
                ),
                await session.scalar(
                    select(func.count(MaintenanceTicket.id)).where(
                        MaintenanceTicket.status == TicketStatus.OPEN
                    )
                ),
                await session.scalar(
                    select(func.count(MaintenanceTicket.id)).where(
                        MaintenanceTicket.status == TicketStatus.OPEN,
                        MaintenanceTicket.priority == Severity.CRITICAL,
                    )
                ),
            )

    total, active_count, offline_count, open_count, critical_open_count = asyncio.run(
        direct_counts()
    )

    assert dashboard.json()["kpis"] == {
        "total_machines": total,
        "active_machines": active_count,
        "offline_machines": offline_count,
        "open_tickets": open_count,
        "critical_tickets": critical_open_count,
    }


def test_analytics_auth_and_bounds(client) -> None:
    assert client.get("/api/v1/analytics/mttr?days=0").status_code == 422
