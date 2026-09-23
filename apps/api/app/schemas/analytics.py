from uuid import UUID

from pydantic import BaseModel


class FailureByMachineItem(BaseModel):
    machine_id: UUID
    machine_code: str
    machine_name: str
    failure_count: int


class FailureByMonthItem(BaseModel):
    period: str
    count: int


class FailureByTypeItem(BaseModel):
    failure_type: str
    count: int


class TicketByStatusItem(BaseModel):
    status: str
    count: int


class TicketByPriorityItem(BaseModel):
    priority: str
    count: int


class MTTRResponse(BaseModel):
    average_hours: float
    median_hours: float
    resolved_count: int


class ProblematicMachineItem(BaseModel):
    machine_id: UUID
    machine_code: str
    machine_name: str
    failure_count: int
    high_severity_count: int
    critical_count: int
    open_ticket_count: int
