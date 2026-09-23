import asyncio
from uuid import uuid4

from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.base import Machine, MachineStatus


def test_critical_ticket_schedules_event_after_persistence(client, db_engine, monkeypatch) -> None:
    async def seed_machine():
        factory = async_sessionmaker(db_engine, expire_on_commit=False)
        async with factory() as session:
            machine = Machine(machine_code=f"EV-{uuid4().hex[:6]}", name="Event Test Machine", machine_type="pump", manufacturer="FactoryAI", model="EV", location="Hall E", status=MachineStatus.ACTIVE)
            session.add(machine)
            await session.commit()
            return machine.id, machine.machine_code, machine.name

    machine_id, machine_code, machine_name = asyncio.run(seed_machine())
    email = "event-owner@factoryai.example"
    assert client.post("/api/v1/auth/register", json={"email": email, "full_name": "Event Owner", "password": "factoryai-test-password"}).status_code == 201
    assert client.post("/api/v1/auth/login", data={"username": email, "password": "factoryai-test-password"}).status_code == 200
    events = []

    async def fake_emit(event, payload):
        events.append((event, payload))

    monkeypatch.setattr("app.api.maintenance.emit_event", fake_emit)
    response = client.post("/api/v1/maintenance", json={"machine_id": str(machine_id), "title": "Critical motor alarm", "description": "Inspect motor", "priority": "critical", "status": "open"})
    assert response.status_code == 201
    assert events[0][0] == "ticket.created"
    assert events[0][1]["ticket"]["priority"] == "critical"
    assert events[0][1]["machine"]["machine_code"] == machine_code
    assert events[0][1]["machine"]["name"] == machine_name
    assert "created_at" in events[0][1]["ticket"]


def test_non_critical_ticket_does_not_emit_event(client, db_engine, monkeypatch) -> None:
    async def seed_machine():
        factory = async_sessionmaker(db_engine, expire_on_commit=False)
        async with factory() as session:
            machine = Machine(machine_code=f"EV-{uuid4().hex[:6]}", name="Non Critical Machine", machine_type="pump", manufacturer="FactoryAI", model="EV", location="Hall E", status=MachineStatus.ACTIVE)
            session.add(machine)
            await session.commit()
            return machine.id

    machine_id = asyncio.run(seed_machine())
    email = "event-noncritical@factoryai.example"
    assert client.post("/api/v1/auth/register", json={"email": email, "full_name": "Event User", "password": "factoryai-test-password"}).status_code == 201
    assert client.post("/api/v1/auth/login", data={"username": email, "password": "factoryai-test-password"}).status_code == 200
    events = []

    async def fake_emit(event, payload):
        events.append((event, payload))

    monkeypatch.setattr("app.api.maintenance.emit_event", fake_emit)
    response = client.post("/api/v1/maintenance", json={"machine_id": str(machine_id), "title": "Routine check", "description": "Routine", "priority": "low", "status": "open"})
    assert response.status_code == 201
    assert events == []