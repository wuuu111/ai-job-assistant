from celery import Celery

from app.core.config import get_settings


settings = get_settings()

celery_app = Celery(
    "ai_job_assistant",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_track_started=True,
    task_time_limit=settings.celery_task_time_limit_seconds,
    worker_concurrency=settings.celery_worker_concurrency,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)
