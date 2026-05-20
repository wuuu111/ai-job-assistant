from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=255)
    job_title: str = Field(min_length=1, max_length=255)
    location: str | None = None
    job_url: str | None = None
    raw_jd: str = Field(min_length=20)


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    company_name: str
    job_title: str
    location: str | None
    job_url: str | None
    raw_jd: str
    parsed_json: dict
    required_skills: list[str]
    preferred_skills: list[str]
    responsibilities: list[str]
    created_at: datetime
    updated_at: datetime
