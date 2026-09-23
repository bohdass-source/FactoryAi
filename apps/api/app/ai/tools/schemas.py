from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.db.base import Severity


class MachineInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    machine_code: str = Field(min_length=1, max_length=50)


class HistoryInput(MachineInput):
    days: int = Field(default=365, ge=1, le=730)
    limit: int = Field(default=20, ge=1, le=20)


class MachineFailureInput(MachineInput):
    severity: Severity | None = None
    failure_type: str | None = Field(default=None, max_length=100)
    days: int = Field(default=365, ge=1, le=730)
    limit: int = Field(default=20, ge=1, le=20)


class FailureStatsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    machine_code: str | None = Field(default=None, max_length=50)
    days: int = Field(default=90, ge=1, le=365)
    failure_type: str | None = Field(default=None, max_length=100)


class TicketFilterInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    machine_id: UUID | None = None
    priority: Severity | None = None
    technician_id: UUID | None = None
    top_k: int = Field(default=20, ge=1, le=20)


class FailureSearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str | None = Field(default=None, min_length=1, max_length=100)
    failure_type: str | None = Field(default=None, max_length=100)
    severity: Severity | None = None
    machine_code: str | None = Field(default=None, max_length=50)
    detected_after: datetime | None = None
    detected_before: datetime | None = None
    top_k: int = Field(default=20, ge=1, le=20)


class TicketInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: UUID


class RepeatedFailureInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    failure_type: str = Field(min_length=1, max_length=100)
    days: int = Field(default=365, ge=1, le=730)
    minimum_occurrences: int = Field(default=2, ge=2, le=20)
