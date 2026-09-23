from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.ai.tools.base import ToolDef, tool_registry
from app.ai.tools.schemas import HistoryInput, MachineInput
from app.db.base import Failure, Machine, MaintenanceTicket


async def get_machine(session, params: MachineInput) -> dict:
    machine = await session.scalar(select(Machine).where(Machine.machine_code == params.machine_code))
    return {"data": [] if machine is None else [{"id": str(machine.id), "machine_code": machine.machine_code, "name": machine.name, "type": machine.machine_type, "location": machine.location, "manufacturer": machine.manufacturer, "model": machine.model, "status": machine.status.value}], "count": 0 if machine is None else 1}


async def get_machine_history(session, params: HistoryInput) -> dict:
    machine = await session.scalar(select(Machine).where(Machine.machine_code == params.machine_code))
    if machine is None:
        return {"data": [], "count": 0}
    since = datetime.now(timezone.utc) - timedelta(days=params.days)
    failures = (await session.scalars(select(Failure).where(Failure.machine_id == machine.id, Failure.detected_at >= since).order_by(Failure.detected_at.desc()).limit(params.limit))).all()
    tickets = (await session.scalars(select(MaintenanceTicket).where(MaintenanceTicket.machine_id == machine.id).order_by(MaintenanceTicket.created_at.desc()).limit(params.limit))).all()
    return {"data": [{"machine_code": machine.machine_code, "failures": [{"id": str(item.id), "title": item.title, "failure_type": item.failure_type, "severity": item.severity.value, "detected_at": item.detected_at.isoformat()} for item in failures], "tickets": [{"id": str(item.id), "title": item.title, "priority": item.priority.value, "status": item.status.value, "created_at": item.created_at.isoformat()} for item in tickets]}], "count": 1}


tool_registry.update({
    "get_machine": ToolDef("get_machine", "Find one machine by exact machine code.", MachineInput, get_machine),
    "get_machine_history": ToolDef("get_machine_history", "Summarize machine failures and tickets over a bounded period.", HistoryInput, get_machine_history),
})
