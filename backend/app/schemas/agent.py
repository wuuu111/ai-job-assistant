from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class BatchJobTriageCreate(BaseModel):
    resume_id: UUID
    job_urls: list[HttpUrl] = Field(min_length=1, max_length=10)


class AgentRunCreated(BaseModel):
    run_id: UUID
    status: str


class AgentStepRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_run_id: UUID
    node_name: str
    status: str
    input_summary: dict
    output_summary: dict
    latency_ms: int | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class AgentArtifactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_run_id: UUID
    type: str
    name: str
    data: dict
    created_at: datetime
    updated_at: datetime


class AgentRunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID
    mode: str
    status: str
    input_json: dict
    summary: dict
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class AgentRunRead(AgentRunSummary):
    steps: list[AgentStepRead]
    artifacts: list[AgentArtifactRead]


class AgentRunConfirm(BaseModel):
    candidate_ids: list[str] = Field(default_factory=list, max_length=10)


class AgentRunConfirmResult(BaseModel):
    run_id: UUID
    status: str
    created_application_ids: list[UUID]
