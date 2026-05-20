from __future__ import annotations

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class GenerationType(str, Enum):
    cover_letter = "cover_letter"
    resume_bullets = "resume_bullets"
    why_company = "why_company"
    why_role = "why_role"
    interview_qa = "interview_qa"
    linkedin_message = "linkedin_message"
    application_answer = "application_answer"
    follow_up_email = "follow_up_email"


class GenerationCreate(BaseModel):
    resume_id: UUID
    job_id: UUID
    type: GenerationType


class GenerationCreated(BaseModel):
    generation_id: UUID
    status: str


class GenerationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    resume_id: UUID
    job_id: UUID
    type: str
    status: str
    output: str | None
    provider: str | None
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
    cost: float | None
    latency_ms: int | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
