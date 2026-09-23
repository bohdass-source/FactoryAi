from sqlalchemy import select

from app.ai.tools.base import ToolDef, tool_registry
from app.ai.tools.schemas import TicketFilterInput, TicketInput
from app.db.base import MaintenanceTicket, Severity, TicketStatus


async def get_open_tickets(session, params: TicketFilterInput) -> dict:
    filters = [MaintenanceTicket.status == TicketStatus.OPEN]
    if params.machine_id:
        filters.append(MaintenanceTicket.machine_id == params.machine_id)
    if params.priority:
        filters.append(MaintenanceTicket.priority == params.priority)
    if params.technician_id:
        filters.append(MaintenanceTicket.technician_id == params.technician_id)
    items = (await session.scalars(select(MaintenanceTicket).where(*filters).order_by(MaintenanceTicket.created_at.desc()).limit(params.top_k))).all()
    return {"data": [{"id": str(item.id), "title": item.title, "priority": item.priority.value, "status": item.status.value, "machine_id": str(item.machine_id), "technician_id": str(item.technician_id) if item.technician_id else None} for item in items], "count": len(items)}


async def get_critical_tickets(session, params: TicketFilterInput) -> dict:
    filters = [MaintenanceTicket.status == TicketStatus.OPEN, MaintenanceTicket.priority == Severity.CRITICAL]
    if params.machine_id:
        filters.append(MaintenanceTicket.machine_id == params.machine_id)
    if params.technician_id:
        filters.append(MaintenanceTicket.technician_id == params.technician_id)
    items = (await session.scalars(select(MaintenanceTicket).where(*filters).order_by(MaintenanceTicket.created_at.desc()).limit(params.top_k))).all()
    return {"data": [{"id": str(item.id), "title": item.title, "machine_id": str(item.machine_id), "priority": item.priority.value, "status": item.status.value} for item in items], "count": len(items)}


async def get_ticket(session, params: TicketInput) -> dict:
    item = await session.get(MaintenanceTicket, params.ticket_id)
    return {"data": [] if item is None else [{"id": str(item.id), "title": item.title, "status": item.status, "priority": item.priority}], "count": 0 if item is None else 1}


tool_registry.update({
    "get_open_tickets": ToolDef("get_open_tickets", "List open maintenance tickets.", TicketFilterInput, get_open_tickets),
    "get_critical_tickets": ToolDef("get_critical_tickets", "List open critical maintenance tickets.", TicketFilterInput, get_critical_tickets),
})
