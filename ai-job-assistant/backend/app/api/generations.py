from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limit import rate_limit
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.generation import Generation
from app.models.job import Job
from app.models.resume import Resume
from app.models.user import User
from app.schemas.generation import GenerationCreate, GenerationCreated, GenerationRead
from app.workers.tasks import run_generation


router = APIRouter(prefix="/generations", tags=["generations"])


@router.post(
    "",
    response_model=GenerationCreated,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limit())],
)
def create_generation(
    payload: GenerationCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> GenerationCreated:
    settings = get_settings()
    if current_user.credits <= 0:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail="Not enough credits")

    resume = db.scalar(select(Resume.id).where(Resume.id == str(payload.resume_id), Resume.user_id == current_user.id))
    job = db.scalar(select(Job.id).where(Job.id == str(payload.job_id), Job.user_id == current_user.id))
    if resume is None or job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume or job not found")

    running_count = db.scalar(
        select(func.count(Generation.id)).where(
            Generation.user_id == current_user.id,
            Generation.status.in_(["pending", "running"]),
        )
    )
    if running_count and running_count >= settings.max_running_generations_per_user:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many running generations")

    today = datetime.now(timezone.utc).date()
    daily_count = db.scalar(
        select(func.count(Generation.id)).where(
            Generation.user_id == current_user.id,
            Generation.created_at >= datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc),
        )
    )
    if current_user.plan == "free" and daily_count and daily_count >= settings.free_daily_generation_limit:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Daily free generation limit reached")

    generation = Generation(
        user_id=current_user.id,
        resume_id=str(payload.resume_id),
        job_id=str(payload.job_id),
        type=payload.type.value,
        status="pending",
    )
    db.add(generation)
    db.commit()
    db.refresh(generation)
    run_generation.delay(generation.id)
    return GenerationCreated(generation_id=generation.id, status=generation.status)


@router.get("/{generation_id}", response_model=GenerationRead)
def get_generation(
    generation_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Generation:
    generation = db.scalar(
        select(Generation).where(Generation.id == generation_id, Generation.user_id == current_user.id)
    )
    if generation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Generation not found")
    return generation
