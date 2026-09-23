from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.base import Failure, Machine, MachineStatus, MaintenanceTicket, Severity, TicketStatus
from app.db.session import get_db
from app.repositories import analytics_repository
from app.services.analytics_service import get_mttr, period_start
from app.schemas.analytics import FailureByMachineItem, FailureByMonthItem, FailureByTypeItem, MTTRResponse, ProblematicMachineItem, TicketByPriorityItem, TicketByStatusItem

router = APIRouter(prefix="/analytics", tags=["analytics"], dependencies=[Depends(get_current_user)])


def since_days(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


@router.get("/failures-by-machine", response_model=list[FailureByMachineItem])
async def failures_by_machine(days: int = Query(default=90, ge=1, le=3650), top_k: int = Query(default=10, ge=1, le=20), session: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await analytics_repository.failures_by_machine(session, period_start(days), top_k)
    return [FailureByMachineItem(machine_id=machine_id, machine_code=code, machine_name=name, failure_count=count) for machine_id, code, name, count in rows]


@router.get("/failures-by-month", response_model=list[FailureByMonthItem])
async def failures_by_month(days: int = Query(default=365, ge=1, le=3650), session: AsyncSession = Depends(get_db)) -> list[FailureByMonthItem]:
    rows = await analytics_repository.failures_by_month(session, period_start(days))
    return [FailureByMonthItem(period=value.strftime("%Y-%m"), count=count) for value, count in rows]


@router.get("/failures-by-type", response_model=list[FailureByTypeItem])
async def failures_by_type(days: int = Query(default=365, ge=1, le=3650), session: AsyncSession = Depends(get_db)) -> list[FailureByTypeItem]:
    rows = await analytics_repository.failures_by_type(session, period_start(days))
    return [FailureByTypeItem(failure_type=failure_type, count=count) for failure_type, count in rows]


@router.get("/tickets-by-status", response_model=list[TicketByStatusItem])
async def tickets_by_status(days: int = Query(default=90, ge=1, le=3650), session: AsyncSession = Depends(get_db)) -> list[TicketByStatusItem]:
    rows = await analytics_repository.tickets_by_status(session, period_start(days))
    return [TicketByStatusItem(status=status.value, count=count) for status, count in rows]


@router.get("/tickets-by-priority", response_model=list[TicketByPriorityItem])
async def tickets_by_priority(days: int = Query(default=90, ge=1, le=3650), session: AsyncSession = Depends(get_db)) -> list[TicketByPriorityItem]:
    rows = await analytics_repository.tickets_by_priority(session, period_start(days))
    return [TicketByPriorityItem(priority=priority.value, count=count) for priority, count in rows]


@router.get("/mttr")
async def mttr(days: int = Query(default=365, ge=1, le=3650), session: AsyncSession = Depends(get_db)) -> MTTRResponse:
    return await get_mttr(session, days)


@router.get("/problematic-machines")
async def problematic_machines(days: int = Query(default=365, ge=1, le=3650), top_k: int = Query(default=10, ge=1, le=20), session: AsyncSession = Depends(get_db)) -> list[ProblematicMachineItem]:
    rows = await analytics_repository.problematic_machines(session, period_start(days), top_k)
    return [ProblematicMachineItem(machine_id=machine_id, machine_code=code, machine_name=name, failure_count=failures, high_severity_count=high, critical_count=critical, open_ticket_count=open_count) for machine_id, code, name, failures, high, critical, open_count in rows]


@router.get("/dashboard")
async def dashboard(session: AsyncSession = Depends(get_db)) -> dict:
    total_machines = await session.scalar(select(func.count(Machine.id))) or 0
    active = await session.scalar(select(func.count(Machine.id)).where(Machine.status == MachineStatus.ACTIVE)) or 0
    offline = await session.scalar(select(func.count(Machine.id)).where(Machine.status == MachineStatus.OFFLINE)) or 0
    open_tickets = await session.scalar(select(func.count(MaintenanceTicket.id)).where(MaintenanceTicket.status == TicketStatus.OPEN)) or 0
    critical_tickets = await session.scalar(select(func.count(MaintenanceTicket.id)).where(MaintenanceTicket.status == TicketStatus.OPEN, MaintenanceTicket.priority == Severity.CRITICAL)) or 0

    status_rows = (await session.execute(select(MaintenanceTicket.status, func.count(MaintenanceTicket.id)).group_by(MaintenanceTicket.status))).all()
    severity_rows = (await session.execute(select(Failure.severity, func.count(Failure.id)).group_by(Failure.severity))).all()
    since = datetime.now(timezone.utc) - timedelta(days=90)
    top_rows = (await session.execute(
        select(Machine.machine_code, Machine.name, func.count(Failure.id).label("failures"))
        .join(Failure, Failure.machine_id == Machine.id)
        .where(Failure.detected_at >= since)
        .group_by(Machine.id, Machine.machine_code, Machine.name)
        .order_by(desc("failures"))
        .limit(5)
    )).all()
    recent_failures = (await session.execute(select(Failure).order_by(Failure.detected_at.desc()).limit(5))).scalars().all()
    recent_tickets = (await session.execute(select(MaintenanceTicket).order_by(MaintenanceTicket.created_at.desc()).limit(5))).scalars().all()
    month_expr = func.date_trunc("month", Failure.detected_at)
    month_rows = (await session.execute(
        select(month_expr.label("month"), func.count(Failure.id).label("count"))
        .where(Failure.detected_at >= datetime.now(timezone.utc) - timedelta(days=365))
        .group_by(month_expr)
        .order_by(month_expr)
    )).all()

    return {
        "kpis": {"total_machines": total_machines, "active_machines": active, "offline_machines": offline, "open_tickets": open_tickets, "critical_tickets": critical_tickets},
        "tickets_by_status": {str(status): count for status, count in status_rows},
        "failures_by_severity": {str(severity): count for severity, count in severity_rows},
        "top_failure_machines": [{"machine_code": code, "name": name, "failures": count} for code, name, count in top_rows],
        "recent_failures": [{"id": str(item.id), "machine_id": str(item.machine_id), "title": item.title, "severity": item.severity, "detected_at": item.detected_at} for item in recent_failures],
        "recent_tickets": [{"id": str(item.id), "machine_id": str(item.machine_id), "title": item.title, "priority": item.priority, "status": item.status, "created_at": item.created_at} for item in recent_tickets],
        "failures_by_month": [{"month": month.strftime("%Y-%m"), "count": count} for month, count in month_rows],
    }
