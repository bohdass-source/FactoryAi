import asyncio
import os
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.core.security import hash_password
from app.db.base import (
    Document,
    DocumentStatus,
    Failure,
    Machine,
    MachineStatus,
    MaintenanceTicket,
    Severity,
    Technician,
    TicketStatus,
    User,
)
from app.db.session import session_factory

random.seed(42)


async def run() -> None:
    async with session_factory() as session:
        existing = await session.scalar(select(func.count(Machine.id)))
        if existing:
            print("Seed skipped: machines already exist")
            return

        now = datetime.now(timezone.utc)
        machines: list[Machine] = []
        machine_types = ["cnc_mill", "conveyor", "compressor", "hydraulic_press", "robotic_arm", "pump"]
        for index in range(1, 25):
            code = f"M-{100 + index}"
            status = MachineStatus.OFFLINE if code == "M-102" or index in (8, 17) else MachineStatus.MAINTENANCE if index in (5, 14) else MachineStatus.ACTIVE
            machines.append(Machine(machine_code=code, name=f"{machine_types[(index - 1) % len(machine_types)].replace('_', ' ').title()} {index:02d}", machine_type=machine_types[(index - 1) % len(machine_types)], manufacturer="Northline Industrial", model=f"NX-{index:03d}", location=f"Hall {(index - 1) % 4 + 1}", status=status, description="Fictional demo asset for FactoryAI showcase."))
        session.add_all(machines)

        technicians = [
            Technician(name="Maria Volkova", specialization="mechanical", email="maria@factoryai.demo"),
            Technician(name="Pavel Orlov", specialization="electrical", email="pavel@factoryai.demo"),
            Technician(name="Nina Petrova", specialization="hydraulics", email="nina@factoryai.demo"),
            Technician(name="Denis Kim", specialization="automation", email="denis@factoryai.demo"),
        ]
        session.add_all(technicians)
        password = os.getenv("SEED_DEMO_PASSWORD", "factoryai-demo-password")
        session.add_all([
            User(email="alexey@factoryai.demo", full_name="Alexey Smirnov", hashed_password=hash_password(password), role="manager"),
            User(email="technician@factoryai.demo", full_name="Demo Technician", hashed_password=hash_password(password), role="technician"),
        ])
        await session.flush()

        failures: list[Failure] = []
        templates = [
            ("Motor overheating", "motor", Severity.HIGH),
            ("Bearing vibration", "mechanical", Severity.MEDIUM),
            ("Hydraulic pressure drop", "hydraulic", Severity.HIGH),
            ("Sensor fault", "electrical", Severity.LOW),
            ("Unexpected shutdown", "control", Severity.CRITICAL),
        ]
        m102 = next(machine for machine in machines if machine.machine_code == "M-102")
        for offset in range(120):
            machine = m102 if offset < 3 else random.choice(machines)
            title, failure_type, severity = ("Motor overheating", "motor", Severity.HIGH) if offset < 3 else random.choice(templates)
            failures.append(Failure(machine_id=machine.id, title=title, description=f"{title} observed during routine monitoring.", failure_type=failure_type, severity=severity, detected_at=now - timedelta(days=random.randint(1, 365), hours=random.randint(0, 23))))
        session.add_all(failures)
        await session.flush()

        tickets: list[MaintenanceTicket] = []
        for index in range(30):
            machine = m102 if index == 0 else random.choice(machines)
            status = TicketStatus.OPEN if index < 8 else random.choice(list(TicketStatus))
            priority = Severity.CRITICAL if index in (0, 1) else random.choice(list(Severity))
            tickets.append(MaintenanceTicket(machine_id=machine.id, failure_id=random.choice([failure.id for failure in failures if failure.machine_id == machine.id]), technician_id=random.choice(technicians).id, title="Investigate recurring motor signal" if index == 0 else f"Maintenance task {index + 1:02d}", description="Fictional maintenance ticket for demo analytics.", priority=priority, status=status, created_at=now - timedelta(days=random.randint(1, 120)), resolved_at=now - timedelta(days=random.randint(1, 30)) if status in (TicketStatus.RESOLVED, TicketStatus.CLOSED) else None))
        session.add_all(tickets)
        await session.flush()

        user = await session.scalar(select(User).where(User.email == "alexey@factoryai.demo"))
        session.add_all([Document(filename=name, document_type="maintenance_manual", machine_id=m102.id if index < 2 else None, uploaded_by=user.id, processing_status=DocumentStatus.UPLOADED, chunk_count=0, file_path=f"uploads/seed/{name}", file_size=0) for index, name in enumerate(["Motor Maintenance Manual.pdf", "Hydraulics Service Guide.pdf", "Safety Procedures.pdf", "CNC Troubleshooting.pdf"])])
        await session.commit()
        print("Seed complete: 24 machines, 120 failures, 30 tickets, 4 documents")


if __name__ == "__main__":
    asyncio.run(run())
