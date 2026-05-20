from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.job import Job
from app.models.user import User
from app.schemas.job import JobCreate, JobRead
from app.services.jd_parser import parse_job_description


router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobRead, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Job:
    parsed = parse_job_description(payload.raw_jd)
    job = Job(
        user_id=current_user.id,
        company_name=payload.company_name,
        job_title=payload.job_title,
        location=payload.location,
        job_url=payload.job_url,
        raw_jd=payload.raw_jd,
        parsed_json=parsed,
        required_skills=parsed["required_skills"],
        preferred_skills=parsed["preferred_skills"],
        responsibilities=parsed["responsibilities"],
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("", response_model=list[JobRead])
def list_jobs(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[Job]:
    return list(db.scalars(select(Job).where(Job.user_id == current_user.id).order_by(Job.created_at.desc())))


@router.get("/{job_id}", response_model=JobRead)
def get_job(
    job_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Job:
    job = db.scalar(select(Job).where(Job.id == job_id, Job.user_id == current_user.id))
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return job
