from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker

from app.models.agent import AgentArtifact, AgentRun
from app.models.resume import Resume
from app.services.agent_fetcher import FetchResult
from app.services.agent_workflow import execute_batch_job_triage


def test_agent_workflow_handles_partial_fetch_failure(
    db_session: Session,
    monkeypatch,
) -> None:
    resume = Resume(
        user_id="user-1",
        title="Resume",
        original_file_path="/tmp/resume.txt",
        raw_text="Skills\nPython, SQL\nProjects\nBuilt APIs at university",
        parsed_json={"skills": ["Python", "SQL"]},
    )
    db_session.add(resume)
    db_session.flush()
    run = AgentRun(
        user_id="user-1",
        resume_id=resume.id,
        mode="batch_job_triage",
        status="pending",
        thread_id="test-thread",
        input_json={"job_urls": ["https://example.com/good", "https://example.com/bad"]},
        summary={},
    )
    db_session.add(run)
    db_session.commit()

    def fake_fetch(url: str) -> FetchResult:
        if "bad" in url:
            return FetchResult(url=url, status="fetch_failed", error_message="boom")
        return FetchResult(
            url=url,
            status="success",
            html="<html><body><h1>Backend Intern</h1><p>Required Python and SQL. Build APIs. "
            "Collaborate with engineers. Preferred Docker. Analyze production data. "
            "Responsibilities include backend services and API development. Work with product teams "
            "to design scalable services, maintain documentation, improve observability, and support "
            "feature launches for student-facing software products.</p></body></html>",
        )

    monkeypatch.setattr("app.services.agent_workflow.fetch_public_html", fake_fetch)
    TestSessionLocal = sessionmaker(bind=db_session.bind, autocommit=False, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr("app.services.agent_workflow.SessionLocal", TestSessionLocal)
    execute_batch_job_triage(run.id)
    db_session.refresh(run)

    assert run.status == "waiting_for_review"
    ranking = db_session.query(AgentArtifact).filter_by(agent_run_id=run.id, type="ranking").one()
    candidates = ranking.data["candidates"]
    assert len(candidates) == 2
    assert candidates[0]["status"] == "ready"
    assert candidates[1]["status"] == "needs_manual_jd"
