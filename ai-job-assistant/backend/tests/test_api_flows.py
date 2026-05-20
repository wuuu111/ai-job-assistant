from io import BytesIO

from fastapi.testclient import TestClient


def test_resume_upload(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/resumes/upload",
        headers=auth_headers,
        files={"file": ("resume.txt", BytesIO(b"Skills\nPython, SQL\nProjects\nBuilt APIs"), "text/plain")},
        data={"title": "Test resume"},
    )
    assert response.status_code == 201
    assert response.json()["title"] == "Test resume"


def test_job_creation_match_and_generation_task(client: TestClient, auth_headers: dict[str, str]) -> None:
    resume_response = client.post(
        "/api/resumes/upload",
        headers=auth_headers,
        files={"file": ("resume.txt", BytesIO(b"Skills\nPython, SQL\nProjects\nBuilt APIs"), "text/plain")},
        data={"title": "Test resume"},
    )
    job_response = client.post(
        "/api/jobs",
        headers=auth_headers,
        json={
            "company_name": "Acme",
            "job_title": "Software Intern",
            "location": "Remote",
            "raw_jd": "Required Python and SQL. Responsibilities include build APIs and analyze data.",
        },
    )
    assert job_response.status_code == 201

    match_response = client.post(
        "/api/match",
        headers=auth_headers,
        json={"resume_id": resume_response.json()["id"], "job_id": job_response.json()["id"]},
    )
    assert match_response.status_code == 201
    assert match_response.json()["match_score"] >= 0

    generation_response = client.post(
        "/api/generations",
        headers=auth_headers,
        json={
            "resume_id": resume_response.json()["id"],
            "job_id": job_response.json()["id"],
            "type": "cover_letter",
        },
    )
    assert generation_response.status_code == 202
    assert generation_response.json()["status"] == "pending"
