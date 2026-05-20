from io import BytesIO

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent import AgentArtifact, AgentRun


def _create_resume(client: TestClient, auth_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/resumes/upload",
        headers=auth_headers,
        files={"file": ("resume.txt", BytesIO(b"Skills\nPython, SQL\nProjects\nBuilt APIs"), "text/plain")},
        data={"title": "Agent resume"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_create_agent_run_and_get_detail(client: TestClient, auth_headers: dict[str, str]) -> None:
    resume_id = _create_resume(client, auth_headers)
    response = client.post(
        "/api/agent-runs/batch-job-triage",
        headers=auth_headers,
        json={"resume_id": resume_id, "job_urls": ["https://example.com/job"]},
    )
    assert response.status_code == 202
    run_id = response.json()["run_id"]

    detail = client.get(f"/api/agent-runs/{run_id}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["status"] == "pending"


def test_confirm_agent_run_creates_applications(
    client: TestClient,
    auth_headers: dict[str, str],
    db_session: Session,
) -> None:
    resume_id = _create_resume(client, auth_headers)
    job_response = client.post(
        "/api/jobs",
        headers=auth_headers,
        json={
            "company_name": "Acme",
            "job_title": "Backend Intern",
            "raw_jd": "Required Python and SQL. Responsibilities include build APIs and analyze data.",
        },
    )
    run_response = client.post(
        "/api/agent-runs/batch-job-triage",
        headers=auth_headers,
        json={"resume_id": resume_id, "job_urls": ["https://example.com/job"]},
    )
    run = db_session.scalar(select(AgentRun).where(AgentRun.id == run_response.json()["run_id"]))
    assert run is not None
    run.status = "waiting_for_review"
    db_session.add(
        AgentArtifact(
            agent_run_id=run.id,
            user_id=run.user_id,
            type="pending_confirmation",
            name="Pending",
            data={
                "candidates": [
                    {
                        "candidate_id": job_response.json()["id"],
                        "job_id": job_response.json()["id"],
                        "status": "ready",
                        "priority": "High",
                    }
                ]
            },
        )
    )
    db_session.commit()

    response = client.post(
        f"/api/agent-runs/{run.id}/confirm",
        headers=auth_headers,
        json={"candidate_ids": [job_response.json()["id"]]},
    )
    assert response.status_code == 200
    assert len(response.json()["created_application_ids"]) == 1
