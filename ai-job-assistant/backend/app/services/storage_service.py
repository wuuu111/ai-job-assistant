from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import get_settings


class StorageService:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or get_settings().local_storage_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save_upload(self, user_id: str, file: UploadFile) -> str:
        suffix = Path(file.filename or "resume.txt").suffix.lower()
        user_dir = self.base_dir / "users" / user_id / "resumes"
        user_dir.mkdir(parents=True, exist_ok=True)
        file_path = user_dir / f"{uuid4()}{suffix}"
        with file_path.open("wb") as buffer:
            while chunk := file.file.read(1024 * 1024):
                buffer.write(chunk)
        return str(file_path)
