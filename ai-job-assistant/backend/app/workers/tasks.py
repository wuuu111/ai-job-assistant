from __future__ import annotations

import asyncio
import logging
import time

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.generation import Generation
from app.models.job import Job
from app.models.resume import Resume
from app.models.user import User
from app.services.llm_service import get_llm_provider
from app.services.agent_workflow import execute_batch_job_triage
from app.services.prompt_service import build_generation_prompt
from app.workers.celery_app import celery_app


logger = logging.getLogger(__name__)


async def _call_llm_with_retry(prompt: str, attempts: int = 3):
    provider = get_llm_provider()
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return await provider.generate(prompt)
        except Exception as exc:
            last_error = exc
            if attempt == attempts - 1:
                break
            await asyncio.sleep(2**attempt)
    raise RuntimeError(f"LLM call failed after {attempts} attempts: {last_error}")


@celery_app.task(name="run_generation")
def run_generation(generation_id: str) -> None:
    db = SessionLocal()
    try:
        generation = db.scalar(select(Generation).where(Generation.id == generation_id))
        if generation is None:
            logger.warning("Generation not found", extra={"generation_id": generation_id})
            return
        generation.status = "running"
        generation.error_message = None
        db.commit()

        resume = db.scalar(
            select(Resume).where(Resume.id == generation.resume_id, Resume.user_id == generation.user_id)
        )
        job = db.scalar(select(Job).where(Job.id == generation.job_id, Job.user_id == generation.user_id))
        user = db.scalar(select(User).where(User.id == generation.user_id))
        if resume is None or job is None or user is None:
            raise RuntimeError("Generation source data not found")

        prompt = build_generation_prompt(generation.type, resume, job)
        generation.prompt = prompt
        db.commit()

        started = time.perf_counter()
        result = asyncio.run(_call_llm_with_retry(prompt))
        generation.output = result.output
        generation.provider = result.provider
        generation.model = result.model
        generation.input_tokens = result.input_tokens
        generation.output_tokens = result.output_tokens
        generation.cost = result.cost
        generation.latency_ms = result.latency_ms or int((time.perf_counter() - started) * 1000)
        generation.status = "success"
        user.credits = max(0, user.credits - 1)
        db.commit()
    except Exception as exc:
        logger.exception("Generation failed", extra={"generation_id": generation_id})
        generation = db.scalar(select(Generation).where(Generation.id == generation_id))
        if generation is not None:
            generation.status = "failed"
            generation.error_message = str(exc)[:2000]
            db.commit()
    finally:
        db.close()


@celery_app.task(name="run_batch_job_triage")
def run_batch_job_triage(run_id: str) -> None:
    execute_batch_job_triage(run_id)
