# AI Job Application Assistant

Production-oriented MVP for helping students and job seekers tailor application materials to job descriptions.

## Stack

- Frontend: Next.js App Router, TypeScript, Tailwind CSS, shadcn-style UI primitives
- Backend: FastAPI, SQLAlchemy, Alembic
- Database: PostgreSQL
- Queue: Redis + Celery
- Parsing: PDF, DOCX, TXT, MD resume extraction
- LLM: abstract provider interface with OpenAI-compatible implementation
- Storage: local filesystem behind a storage service interface

## Local Setup

1. Copy environment variables:

```bash
cp .env.example .env
```

2. Add `OPENAI_API_KEY` to `.env` if you want live generations.

3. Start the full stack:

```bash
docker compose up --build
```

4. Open:

- Frontend: http://localhost:3000
- Backend docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

The backend service runs Alembic migrations on startup.

## Core Flows

- Register and log in with email/password.
- Upload a PDF, DOCX, TXT, or MD resume.
- Create a job from a pasted job description.
- Run match analysis for a resume and job.
- Start AI generation from `/generate`.
- The generation endpoint returns immediately; Celery performs the LLM call and the UI polls every 2 seconds.
- Track applications and update statuses.

## Backend Notes

- User-specific queries are scoped by `user_id`.
- LLM calls run only in Celery tasks, not request-response endpoints.
- Every generation request is stored in the `generations` table with `pending`, `running`, `success`, or `failed` status.
- Credits are deducted only after a successful generation.
- Resume text, prompts, and LLM outputs are not printed in structured logs.
- Free users are limited by daily generation count and concurrent running generation count.

## Tests

From `backend/`:

```bash
pip install -r requirements.txt
pytest
```

Tests use SQLite overrides and fake Redis/Celery behavior for endpoint-level checks.

## Useful Commands

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend pytest
docker compose exec celery_worker celery -A app.workers.celery_app.celery_app inspect active
```

## Project Layout

```text
ai-job-assistant/
  frontend/
  backend/
  docker-compose.yml
  README.md
  .env.example
```
