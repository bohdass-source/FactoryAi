from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.base import Machine, MachineStatus
from app.db.session import get_db
from app.schemas.machine import MachineCreate, MachinePage, MachineRead, MachineUpdate

router = APIRouter(prefix="/machines", tags=["machines"], dependencies=[Depends(get_current_user)])


def to_read(machine: Machine) -> MachineRead:
    return MachineRead.model_validate({**machine.__dict__, "type": machine.machine_type})


@router.get("", response_model=MachinePage)
async def list_machines(
    search: str | None = None,
    status_filter: MachineStatus | None = Query(default=None, alias="status"),
    type_filter: str | None = Query(default=None, alias="type"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
) -> MachinePage:
    conditions = []
    if search:
        pattern = f"%{search}%"
        conditions.append(or_(Machine.name.ilike(pattern), Machine.machine_code.ilike(pattern)))
    if status_filter:
        conditions.append(Machine.status == status_filter)
    if type_filter:
        conditions.append(Machine.machine_type == type_filter)
    total = await session.scalar(select(func.count(Machine.id)).where(*conditions)) or 0
    result = await session.scalars(select(Machine).where(*conditions).order_by(Machine.machine_code).offset((page - 1) * size).limit(size))
    return MachinePage(items=[to_read(item) for item in result.all()], total=total, page=page, size=size)


@router.get("/{machine_id}", response_model=MachineRead)
async def get_machine(machine_id: UUID, session: AsyncSession = Depends(get_db)) -> MachineRead:
    machine = await session.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    return to_read(machine)


@router.post("", response_model=MachineRead, status_code=201)
async def create_machine(payload: MachineCreate, session: AsyncSession = Depends(get_db)) -> MachineRead:
    machine = Machine(**payload.model_dump(exclude={"type"}), machine_type=payload.type)
    session.add(machine)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Machine code already exists") from None
    await session.refresh(machine)
    return to_read(machine)


@router.patch("/{machine_id}", response_model=MachineRead)
async def update_machine(machine_id: UUID, payload: MachineUpdate, session: AsyncSession = Depends(get_db)) -> MachineRead:
    machine = await session.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    values = payload.model_dump(exclude_unset=True)
    if "type" in values:
        machine.machine_type = values.pop("type")
    for key, value in values.items():
        setattr(machine, key, value)
    await session.commit()
    await session.refresh(machine)
    return to_read(machine)


@router.delete("/{machine_id}", status_code=204)
async def delete_machine(machine_id: UUID, session: AsyncSession = Depends(get_db)) -> Response:
    machine = await session.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    await session.delete(machine)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Machine has related records") from None
    return Response(status_code=204)
