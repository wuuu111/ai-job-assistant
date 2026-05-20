from __future__ import annotations

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.agent import AgentArtifact, AgentRun, AgentStep
from app.models.resume import Resume
from app.models.user import User
from app.schemas.agent import (
    AgentRunConfirm,
    AgentRunConfirmResult,
    AgentRunCreated,
    AgentRunRead,
    AgentRunSummary,
    BatchJobTriageCreate,
)
from app.services.agent_workflow import confirm_agent_run
from app.workers.tasks import run_batch_job_triage


router = APIRouter(prefix="/agent-runs", tags=["agent-runs"])


@router.post("/batch-job-triage", response_model=AgentRunCreated, status_code=status.HTTP_202_ACCEPTED)
def create_batch_job_triage(
    payload: BatchJobTriageCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AgentRunCreated:
    resume = db.scalar(select(Resume.id).where(Resume.id == str(payload.resume_id), Resume.user_id == current_user.id))
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    running_count = db.scalar(
        select(func.count(AgentRun.id)).where(
            AgentRun.user_id == current_user.id,
            AgentRun.status.in_(["pending", "running", "waiting_for_review"]),
        )
    )
    if running_count and running_count >= 1:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Only one active agent run is allowed")
    run = AgentRun(
        user_id=current_user.id,
        resume_id=str(payload.resume_id),
        mode="batch_job_triage",
        status="pending",
        thread_id=f"agent-run-{uuid4()}",
        input_json={"job_urls": [str(url) for url in payload.job_urls]},
        summary={},
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    run_batch_job_triage.delay(run.id)
    return AgentRunCreated(run_id=run.id, status=run.status)


@router.get("", response_model=list[AgentRunSummary])
def list_agent_runs(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[AgentRun]:
    return list(
        db.scalars(select(AgentRun).where(AgentRun.user_id == current_user.id).order_by(AgentRun.created_at.desc()))
    )


@router.get("/{run_id}", response_model=AgentRunRead)
def get_agent_run(
    run_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    run = db.scalar(select(AgentRun).where(AgentRun.id == run_id, AgentRun.user_id == current_user.id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent run not found")
    steps = list(
        db.scalars(
            select(AgentStep).where(AgentStep.agent_run_id == run.id, AgentStep.user_id == current_user.id).order_by(AgentStep.created_at)
        )
    )
    artifacts = list(
        db.scalars(
            select(AgentArtifact)
            .where(AgentArtifact.agent_run_id == run.id, AgentArtifact.user_id == current_user.id)
            .order_by(AgentArtifact.created_at)
        )
    )
    return {
        **run.__dict__,
        "steps": steps,
        "artifacts": artifacts,
    }


@router.post("/{run_id}/confirm", response_model=AgentRunConfirmResult)
def confirm_agent_run_candidates(
    run_id: str,
    payload: AgentRunConfirm,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AgentRunConfirmResult:
    run = db.scalar(select(AgentRun).where(AgentRun.id == run_id, AgentRun.user_id == current_user.id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent run not found")
    if run.status != "waiting_for_review":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Agent run is not waiting for review")
    applications = confirm_agent_run(db, run, payload.candidate_ids)
    db.commit()
    return AgentRunConfirmResult(
        run_id=run.id,
        status=run.status,
        created_application_ids=[application.id for application in applications],
    )
