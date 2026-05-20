from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.resume import Resume
from app.models.user import User
from app.schemas.resume import ResumeRead, ResumeSummary
from app.services.resume_parser import extract_text_from_file, parse_resume_sections, validate_resume_upload
from app.services.storage_service import StorageService


router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload", response_model=ResumeRead, status_code=status.HTTP_201_CREATED)
def upload_resume(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    file: Annotated[UploadFile, File()],
    title: Annotated[str | None, Form()] = None,
    is_default: Annotated[bool, Form()] = False,
) -> Resume:
    validate_resume_upload(file)
    file_path = StorageService().save_upload(current_user.id, file)
    raw_text = extract_text_from_file(file_path)
    if not raw_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Could not extract resume text")
    if is_default:
        db.query(Resume).filter(Resume.user_id == current_user.id).update({Resume.is_default: False})
    resume = Resume(
        user_id=current_user.id,
        title=title or file.filename or "Resume",
        original_file_path=file_path,
        raw_text=raw_text,
        parsed_json=parse_resume_sections(raw_text),
        is_default=is_default,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("", response_model=list[ResumeSummary])
def list_resumes(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[Resume]:
    return list(db.scalars(select(Resume).where(Resume.user_id == current_user.id).order_by(Resume.created_at.desc())))


@router.get("/{resume_id}", response_model=ResumeRead)
def get_resume(
    resume_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Resume:
    resume = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    return resume
