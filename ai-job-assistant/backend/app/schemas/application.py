from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ApplicationCreate(BaseModel):
    job_id: UUID
    status: str = "saved"
    applied_at: datetime | None = None
    deadline: datetime | None = None
    interview_date: datetime | None = None
    notes: str | None = None


class ApplicationUpdate(BaseModel):
    status: str | None = None
    applied_at: datetime | None = None
    deadline: datetime | None = None
    interview_date: datetime | None = None
    notes: str | None = None


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    job_id: UUID
    status: str
    applied_at: datetime | None
    deadline: datetime | None
    interview_date: datetime | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
