from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    machine_code: str = Field(min_length=1, max_length=50)
    problem_description: str = Field(min_length=1, max_length=2000)
    symptoms: list[str] = Field(default_factory=list, max_length=10)

    def model_post_init(self, _context) -> None:
        _ = _context
        self.machine_code = self.machine_code.strip()
        self.problem_description = self.problem_description.strip()
        if not self.machine_code or not self.problem_description:
            raise ValueError("machine_code and problem_description cannot be blank")
        self.symptoms = list(dict.fromkeys(item.strip() for item in self.symptoms if item.strip()))
        if any(len(item) > 200 for item in self.symptoms):
            raise ValueError("Each symptom must be at most 200 characters")


class AgentEvidence(BaseModel):
    source_type: Literal["MACHINE_HISTORY", "SIMILAR_FAILURE", "OPEN_TICKET", "DOCUMENTATION"]
    fact: str
    metadata: dict = Field(default_factory=dict)


class AgentSource(BaseModel):
    document_id: UUID
    filename: str
    page: int
    chunk_id: UUID
    chunk_index: int
    score: float


class AgentRecommendation(BaseModel):
    summary: str
    possible_causes: list[str]
    evidence: list[AgentEvidence]
    recommended_actions: list[str]
    priority: Literal["low", "medium", "high", "critical"]
    sources: list[AgentSource]
    disclaimer: str = "Advisory recommendation. Verify with a qualified engineer."
