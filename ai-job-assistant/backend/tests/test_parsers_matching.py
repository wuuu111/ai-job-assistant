from app.models.job import Job
from app.models.resume import Resume
from app.services.jd_parser import parse_job_description
from app.services.matching_service import compute_match
from app.services.resume_parser import parse_resume_sections


def test_resume_parser_extracts_sections() -> None:
    parsed = parse_resume_sections("Skills\nPython, FastAPI, SQL\nProjects\nBuilt an API")
    assert "python" in [skill.lower() for skill in parsed["skills"]]
    assert "projects" in parsed["sections"]


def test_job_parser_extracts_skills() -> None:
    parsed = parse_job_description("Required: Python, SQL, and React. Responsibilities include build APIs.")
    assert "python" in parsed["required_skills"]
    assert parsed["responsibilities"]


def test_matching_score() -> None:
    resume = Resume(
        user_id="u1",
        title="Resume",
        original_file_path="/tmp/resume.txt",
        raw_text="Skills Python, SQL. Projects: built and deployed an API at university.",
        parsed_json={"skills": ["Python", "SQL"]},
    )
    job = Job(
        user_id="u1",
        company_name="Acme",
        job_title="Backend Intern",
        raw_jd="Required Python, SQL, Docker. Build APIs.",
        parsed_json={"keywords": ["python", "sql", "docker", "api"]},
        required_skills=["python", "sql", "docker"],
        preferred_skills=[],
        responsibilities=["Build APIs"],
    )
    result = compute_match(resume, job)
    assert result["match_score"] > 50
    assert "docker" in result["missing_keywords"]
