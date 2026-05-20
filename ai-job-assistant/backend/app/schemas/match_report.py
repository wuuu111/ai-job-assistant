from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class MatchRequest(BaseModel):
    resume_id: UUID
    job_id: UUID


class MatchReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    resume_id: UUID
    job_id: UUID
    match_score: float
    missing_keywords: list[str]
    strengths: list[str]
    weaknesses: list[str]
    suggestions: list[str]
    created_at: datetime
