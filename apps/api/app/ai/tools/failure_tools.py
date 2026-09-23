from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, desc, func, select

from app.ai.tools.base import ToolDef, tool_registry
from app.ai.tools.schemas import FailureSearchInput, FailureStatsInput, MachineFailureInput, RepeatedFailureInput
from app.db.base import Failure, Machine


async def list_machine_failures(session, params: MachineFailureInput) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=params.days)
    filters = [Machine.machine_code == params.machine_code, Failure.detected_at >= since]
    if params.severity:
        filters.append(Failure.severity == params.severity)
    if params.failure_type:
        filters.append(Failure.failure_type == params.failure_type)
    query = select(Failure).join(Machine).where(*filters).order_by(Failure.detected_at.desc()).limit(params.limit)
    failures = (await session.scalars(query)).all()
    return {"data": [{"id": str(item.id), "title": item.title, "failure_type": item.failure_type, "severity": item.severity.value, "detected_at": item.detected_at.isoformat()} for item in failures], "count": len(failures)}


async def get_failure_statistics(session, params: FailureStatsInput) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=params.days)
    filters = [Failure.detected_at >= since]
    if params.machine_code:
        filters.append(Machine.machine_code == params.machine_code)
    if params.failure_type:
        filters.append(Failure.failure_type == params.failure_type)
    rows = (await session.execute(select(Machine.machine_code, Machine.name, func.count(Failure.id).label("total_failures")).join(Failure).where(*filters).group_by(Machine.id, Machine.machine_code, Machine.name).order_by(func.count(Failure.id).desc()).limit(20))).all()
    return {"data": [{"machine_code": code, "name": name, "total_failures": total} for code, name, total in rows], "count": len(rows)}


async def search_failures(session, params: FailureSearchInput) -> dict:
    filters = []
    if params.query:
        pattern = f"%{params.query}%"
        filters.append(Failure.title.ilike(pattern) | Failure.description.ilike(pattern))
    if params.failure_type:
        filters.append(Failure.failure_type == params.failure_type)
    if params.severity:
        filters.append(Failure.severity == params.severity)
    if params.machine_code:
        filters.append(Machine.machine_code == params.machine_code)
    if params.detected_after:
        filters.append(Failure.detected_at >= params.detected_after)
    if params.detected_before:
        filters.append(Failure.detected_at <= params.detected_before)
    query = select(Failure).join(Machine, Machine.id == Failure.machine_id).where(and_(*filters)).order_by(Failure.detected_at.desc()).limit(params.top_k)
    items = (await session.scalars(query)).all()
    return {"data": [{"id": str(item.id), "title": item.title, "failure_type": item.failure_type, "severity": item.severity.value, "detected_at": item.detected_at.isoformat()} for item in items], "count": len(items)}


async def get_repeated_failures(session, params: RepeatedFailureInput) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=params.days)
    rows = (await session.execute(select(Machine.machine_code, Machine.name, func.count(Failure.id).label("occurrences"), func.max(Failure.detected_at).label("last_failure")).join(Failure).where(Failure.failure_type == params.failure_type, Failure.detected_at >= since).group_by(Machine.id, Machine.machine_code, Machine.name).having(func.count(Failure.id) >= params.minimum_occurrences).order_by(desc("occurrences"), desc("last_failure")).limit(20))).all()
    return {"data": [{"machine_code": code, "machine_name": name, "failure_type": params.failure_type, "occurrences": occurrences, "last_failure": last_failure.isoformat()} for code, name, occurrences, last_failure in rows], "count": len(rows)}


tool_registry.update({
    "list_machine_failures": ToolDef("list_machine_failures", "List bounded failures for an exact machine code.", MachineFailureInput, list_machine_failures),
    "get_failure_statistics": ToolDef("get_failure_statistics", "Aggregate failures with bounded days and optional type.", FailureStatsInput, get_failure_statistics),
    "search_failures": ToolDef("search_failures", "Search failure title and description with a bounded result limit.", FailureSearchInput, search_failures),
    "get_repeated_failures": ToolDef("get_repeated_failures", "Find machines with repeated occurrences of one failure type.", RepeatedFailureInput, get_repeated_failures),
})
