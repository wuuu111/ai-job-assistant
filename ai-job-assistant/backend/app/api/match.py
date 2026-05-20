from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.job import Job
from app.models.match_report import MatchReport
from app.models.resume import Resume
from app.models.user import User
from app.schemas.match_report import MatchReportRead, MatchRequest
from app.services.matching_service import compute_match


router = APIRouter(prefix="/match", tags=["match"])


@router.post("", response_model=MatchReportRead, status_code=status.HTTP_201_CREATED)
def create_match_report(
    payload: MatchRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MatchReport:
    resume = db.scalar(select(Resume).where(Resume.id == str(payload.resume_id), Resume.user_id == current_user.id))
    job = db.scalar(select(Job).where(Job.id == str(payload.job_id), Job.user_id == current_user.id))
    if resume is None or job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume or job not found")
    result = compute_match(resume, job)
    report = MatchReport(user_id=current_user.id, resume_id=resume.id, job_id=job.id, **result)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
