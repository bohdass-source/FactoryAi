from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.base import Failure, Machine, MaintenanceTicket, Severity, Technician, TicketStatus
from app.db.session import get_db
from app.schemas.maintenance import (
    FailureCreate,
    FailureRead,
    FailureUpdate,
    TechnicianCreate,
    TechnicianRead,
    TicketCreate,
    TicketRead,
    TicketUpdate,
)
from app.services.event_service import emit_event

router = APIRouter(prefix="", tags=["maintenance"], dependencies=[Depends(get_current_user)])


async def require(session: AsyncSession, model: type, item_id: UUID, label: str):
    item = await session.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return item


@router.post("/failures", response_model=FailureRead, status_code=201)
async def create_failure(payload: FailureCreate, session: AsyncSession = Depends(get_db)) -> Failure:
    await require(session, Machine, payload.machine_id, "Machine")
    failure = Failure(**payload.model_dump())
    session.add(failure)
    await session.commit()
    await session.refresh(failure)
    return failure


@router.get("/failures", response_model=list[FailureRead])
async def list_failures(
    machine_id: UUID | None = None,
    severity: Severity | None = None,
    failure_type: str | None = Query(default=None, alias="type"),
    detected_after: datetime | None = None,
    detected_before: datetime | None = None,
    session: AsyncSession = Depends(get_db),
) -> list[Failure]:
    filters = []
    if machine_id:
        filters.append(Failure.machine_id == machine_id)
    if severity:
        filters.append(Failure.severity == severity)
    if failure_type:
        filters.append(Failure.failure_type == failure_type)
    if detected_after:
        filters.append(Failure.detected_at >= detected_after)
    if detected_before:
        filters.append(Failure.detected_at <= detected_before)
    result = await session.scalars(select(Failure).where(and_(*filters)).order_by(Failure.detected_at.desc()))
    return list(result.all())


@router.patch("/failures/{failure_id}", response_model=FailureRead)
async def update_failure(failure_id: UUID, payload: FailureUpdate, session: AsyncSession = Depends(get_db)) -> Failure:
    failure = await require(session, Failure, failure_id, "Failure")
    values = payload.model_dump(exclude_unset=True)
    if values.pop("resolved", False):
        failure.resolved_at = datetime.now(timezone.utc)
    for key, value in values.items():
        setattr(failure, key, value)
    await session.commit()
    await session.refresh(failure)
    return failure


@router.delete("/failures/{failure_id}", status_code=204)
async def delete_failure(failure_id: UUID, session: AsyncSession = Depends(get_db)) -> None:
    failure = await require(session, Failure, failure_id, "Failure")
    linked = await session.scalar(select(MaintenanceTicket.id).where(MaintenanceTicket.failure_id == failure_id).limit(1))
    if linked:
        raise HTTPException(status_code=409, detail="Failure has related tickets")
    await session.delete(failure)
    await session.commit()


@router.get("/technicians", response_model=list[TechnicianRead])
async def list_technicians(session: AsyncSession = Depends(get_db)) -> list[Technician]:
    result = await session.scalars(select(Technician).where(Technician.active.is_(True)).order_by(Technician.name))
    return list(result.all())


@router.get("/machines/{machine_id}/failures", response_model=list[FailureRead])
async def machine_failures(machine_id: UUID, session: AsyncSession = Depends(get_db)) -> list[Failure]:
    await require(session, Machine, machine_id, "Machine")
    result = await session.scalars(select(Failure).where(Failure.machine_id == machine_id).order_by(Failure.detected_at.desc()))
    return list(result.all())


@router.get("/machines/{machine_id}/tickets", response_model=list[TicketRead])
async def machine_tickets(machine_id: UUID, session: AsyncSession = Depends(get_db)) -> list[MaintenanceTicket]:
    await require(session, Machine, machine_id, "Machine")
    return await list_ticket_query(session, machine_id=machine_id)


@router.post("/technicians", response_model=TechnicianRead, status_code=201)
async def create_technician(payload: TechnicianCreate, session: AsyncSession = Depends(get_db)) -> Technician:
    technician = Technician(**payload.model_dump())
    session.add(technician)
    await session.commit()
    await session.refresh(technician)
    return technician


async def list_ticket_query(
    session: AsyncSession,
    machine_id: UUID | None = None,
    technician_id: UUID | None = None,
    priority: Severity | None = None,
    ticket_status: TicketStatus | None = None,
    search: str | None = None,
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    sort: str = "created_at",
    order: str = "desc",
) -> list[MaintenanceTicket]:
    filters = []
    for field, value in ((MaintenanceTicket.machine_id, machine_id), (MaintenanceTicket.technician_id, technician_id), (MaintenanceTicket.priority, priority), (MaintenanceTicket.status, ticket_status)):
        if value is not None:
            filters.append(field == value)
    if search:
        filters.append(MaintenanceTicket.title.ilike(f"%{search}%"))
    if created_after:
        filters.append(MaintenanceTicket.created_at >= created_after)
    if created_before:
        filters.append(MaintenanceTicket.created_at <= created_before)
    sort_column = MaintenanceTicket.priority if sort == "priority" else MaintenanceTicket.created_at
    sort_column = sort_column.asc() if order == "asc" else sort_column.desc()
    result = await session.scalars(select(MaintenanceTicket).where(and_(*filters)).order_by(sort_column))
    return list(result.all())


@router.get("/maintenance", response_model=list[TicketRead])
async def list_tickets(
    machine_id: UUID | None = None,
    technician_id: UUID | None = None,
    priority: Severity | None = None,
    status: TicketStatus | None = None,
    search: str | None = None,
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    sort: str = Query(default="created_at", pattern="^(created_at|priority)$"),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
    session: AsyncSession = Depends(get_db),
) -> list[MaintenanceTicket]:
    return await list_ticket_query(session, machine_id, technician_id, priority, status, search, created_after, created_before, sort, order)


@router.post("/maintenance", response_model=TicketRead, status_code=201)
async def create_ticket(payload: TicketCreate, background_tasks: BackgroundTasks, session: AsyncSession = Depends(get_db)) -> MaintenanceTicket:
    await require(session, Machine, payload.machine_id, "Machine")
    if payload.failure_id:
        failure = await require(session, Failure, payload.failure_id, "Failure")
        if failure.machine_id != payload.machine_id:
            raise HTTPException(status_code=422, detail="Failure does not belong to machine")
    if payload.technician_id:
        await require(session, Technician, payload.technician_id, "Technician")
    ticket = MaintenanceTicket(**payload.model_dump())
    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)
    if ticket.priority == Severity.CRITICAL:
        machine = await session.get(Machine, ticket.machine_id)
        background_tasks.add_task(emit_event, "ticket.created", {"ticket": {"id": str(ticket.id), "title": ticket.title, "description": ticket.description, "status": ticket.status.value, "priority": ticket.priority.value, "machine_id": str(ticket.machine_id), "created_at": ticket.created_at.isoformat()}, "machine": {"id": str(machine.id), "machine_code": machine.machine_code, "name": machine.name}})
    return ticket


@router.patch("/maintenance/{ticket_id}", response_model=TicketRead)
async def update_ticket(ticket_id: UUID, payload: TicketUpdate, session: AsyncSession = Depends(get_db)) -> MaintenanceTicket:
    ticket = await require(session, MaintenanceTicket, ticket_id, "Ticket")
    values = payload.model_dump(exclude_unset=True)
    if values.get("technician_id"):
        await require(session, Technician, values["technician_id"], "Technician")
    if values.get("status") in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
        ticket.resolved_at = ticket.resolved_at or datetime.now(timezone.utc)
    for key, value in values.items():
        setattr(ticket, key, value)
    await session.commit()
    await session.refresh(ticket)
    return ticket
