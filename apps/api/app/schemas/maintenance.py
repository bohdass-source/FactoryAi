from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.db.base import Severity, TicketStatus


class FailureCreate(BaseModel):
    machine_id: UUID
    title: str = Field(min_length=1, max_length=200)
    description: str
    failure_type: str = Field(min_length=1, max_length=100)
    severity: Severity
    detected_at: datetime


class FailureUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    failure_type: str | None = Field(default=None, min_length=1, max_length=100)
    severity: Severity | None = None
    resolved: bool | None = None


class FailureRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    machine_id: UUID
    title: str
    description: str
    failure_type: str
    severity: Severity
    detected_at: datetime
    resolved_at: datetime | None


class TechnicianCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    specialization: str = Field(min_length=1, max_length=200)
    email: str
    active: bool = True


class TechnicianRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    name: str
    specialization: str
    email: str
    active: bool


class TicketCreate(BaseModel):
    machine_id: UUID
    failure_id: UUID | None = None
    technician_id: UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    description: str
    priority: Severity
    status: TicketStatus = TicketStatus.OPEN


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    priority: Severity | None = None
    status: TicketStatus | None = None
    technician_id: UUID | None = None


class TicketRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    machine_id: UUID
    failure_id: UUID | None
    technician_id: UUID | None
    title: str
    description: str
    priority: Severity
    status: TicketStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
