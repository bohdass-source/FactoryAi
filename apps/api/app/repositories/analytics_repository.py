from datetime import datetime

from sqlalchemy import case, desc, extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Failure, Machine, MaintenanceTicket, Severity, TicketStatus


async def failures_by_machine(session: AsyncSession, since: datetime, limit: int):
    return (await session.execute(select(Machine.id, Machine.machine_code, Machine.name, func.count(Failure.id).label("failure_count")).join(Failure, Failure.machine_id == Machine.id).where(Failure.detected_at >= since).group_by(Machine.id, Machine.machine_code, Machine.name).order_by(desc("failure_count"), Machine.machine_code).limit(limit))).all()


async def failures_by_month(session: AsyncSession, since: datetime):
    period = func.date_trunc("month", Failure.detected_at)
    return (await session.execute(select(period.label("period"), func.count(Failure.id).label("count")).where(Failure.detected_at >= since).group_by(period).order_by(period))).all()


async def failures_by_type(session: AsyncSession, since: datetime):
    return (await session.execute(select(Failure.failure_type, func.count(Failure.id).label("count")).where(Failure.detected_at >= since).group_by(Failure.failure_type).order_by(desc("count"), Failure.failure_type))).all()


async def tickets_by_status(session: AsyncSession, since: datetime):
    return (await session.execute(select(MaintenanceTicket.status, func.count(MaintenanceTicket.id).label("count")).where(MaintenanceTicket.created_at >= since).group_by(MaintenanceTicket.status).order_by(desc("count"), MaintenanceTicket.status))).all()


async def tickets_by_priority(session: AsyncSession, since: datetime):
    return (await session.execute(select(MaintenanceTicket.priority, func.count(MaintenanceTicket.id).label("count")).where(MaintenanceTicket.created_at >= since).group_by(MaintenanceTicket.priority).order_by(desc("count"), MaintenanceTicket.priority))).all()


async def mttr(session: AsyncSession, since: datetime):
    duration = extract("epoch", Failure.resolved_at - Failure.detected_at) / 3600
    valid = [Failure.resolved_at.is_not(None), Failure.detected_at >= since, Failure.resolved_at >= Failure.detected_at]
    row = (await session.execute(select(func.avg(duration).label("average_hours"), func.percentile_cont(0.5).within_group(duration).label("median_hours"), func.count(Failure.id).label("resolved_count")).where(*valid))).one()
    return row


async def problematic_machines(session: AsyncSession, since: datetime, limit: int):
    failures = select(Failure.machine_id.label("machine_id"), func.count(Failure.id).label("failure_count"), func.count(case((Failure.severity == Severity.HIGH, 1))).label("high_severity_count"), func.count(case((Failure.severity == Severity.CRITICAL, 1))).label("critical_count")).where(Failure.detected_at >= since).group_by(Failure.machine_id).subquery()
    tickets = select(MaintenanceTicket.machine_id.label("machine_id"), func.count(MaintenanceTicket.id).label("open_ticket_count")).where(MaintenanceTicket.status == TicketStatus.OPEN).group_by(MaintenanceTicket.machine_id).subquery()
    return (await session.execute(select(Machine.id, Machine.machine_code, Machine.name, failures.c.failure_count, failures.c.high_severity_count, failures.c.critical_count, func.coalesce(tickets.c.open_ticket_count, 0).label("open_ticket_count")).join(failures, failures.c.machine_id == Machine.id).outerjoin(tickets, tickets.c.machine_id == Machine.id).order_by(desc("critical_count"), desc("high_severity_count"), desc("failure_count"), Machine.machine_code).limit(limit))).all()
