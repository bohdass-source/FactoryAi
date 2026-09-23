from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.db.base import MachineStatus


class MachineCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    machine_code: str = Field(min_length=1, max_length=50)
    type: str = Field(min_length=1, max_length=100)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=200)
    installation_date: date | None = None
    status: MachineStatus = MachineStatus.ACTIVE
    description: str | None = None


class MachineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    type: str | None = Field(default=None, min_length=1, max_length=100)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, min_length=1, max_length=200)
    installation_date: date | None = None
    status: MachineStatus | None = None
    description: str | None = None


class MachineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID
    name: str
    machine_code: str
    type: str
    manufacturer: str
    model: str
    location: str
    installation_date: date | None
    status: MachineStatus
    description: str | None
    created_at: datetime
    updated_at: datetime


class MachinePage(BaseModel):
    items: list[MachineRead]
    total: int
    page: int
    size: int
