from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ResumeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    original_file_path: str
    raw_text: str
    parsed_json: dict
    is_default: bool
    created_at: datetime
    updated_at: datetime


class ResumeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    parsed_json: dict
    is_default: bool
    created_at: datetime
