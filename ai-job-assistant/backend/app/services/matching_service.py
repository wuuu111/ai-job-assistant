from __future__ import annotations

import re

from app.models.job import Job
from app.models.resume import Resume
from app.services.jd_parser import extract_keywords


def _normalize_items(items: list[str]) -> set[str]:
    return {item.lower().strip() for item in items if item and item.strip()}


def _contains_any(text: str, terms: set[str]) -> set[str]:
    lower = text.lower()
    return {term for term in terms if term in lower}


def compute_match(resume: Resume, job: Job) -> dict:
    resume_text = resume.raw_text.lower()
    resume_skills = _normalize_items(resume.parsed_json.get("skills", []))
    job_skills = _normalize_items(job.required_skills + job.preferred_skills)
    if not resume_skills:
        resume_skills = _contains_any(resume_text, job_skills)

    matched_skills = resume_skills.intersection(job_skills)
    skill_score = len(matched_skills) / len(job_skills) if job_skills else 0.5

    keywords = _normalize_items(job.parsed_json.get("keywords", [])) or set(extract_keywords(job.raw_jd))
    matched_keywords = _contains_any(resume_text, keywords)
    keyword_score = len(matched_keywords) / len(keywords) if keywords else 0.5

    project_terms = {"project", "built", "developed", "implemented", "designed", "deployed", "analyzed"}
    role_terms = _normalize_items(re.findall(r"[A-Za-z][A-Za-z0-9.+#-]{2,}", job.job_title))
    project_score = min(1.0, (len(_contains_any(resume_text, project_terms | role_terms)) / 5))

    education_terms = {"bachelor", "master", "university", "college", "degree", "computer science", "engineering"}
    education_score = 1.0 if _contains_any(resume_text, education_terms) else 0.3

    match_score = 100 * (
        0.4 * skill_score + 0.3 * project_score + 0.2 * keyword_score + 0.1 * education_score
    )
    missing_keywords = sorted((keywords | job_skills) - matched_keywords - matched_skills)[:20]
    strengths = []
    weaknesses = []
    suggestions = []
    if matched_skills:
        strengths.append(f"Relevant skills found: {', '.join(sorted(matched_skills)[:8])}.")
    if project_score >= 0.6:
        strengths.append("Resume includes project or implementation language aligned with the role.")
    if missing_keywords:
        weaknesses.append("Important JD keywords are not clearly reflected in the resume.")
        suggestions.append("Add truthful examples that demonstrate the missing skills or responsibilities.")
    if skill_score < 0.5:
        suggestions.append("Move the most relevant technical skills into a visible skills section.")
    if not strengths:
        strengths.append("The resume has enough source material to begin tailoring, but relevance can be clearer.")

    return {
        "match_score": round(match_score, 2),
        "missing_keywords": missing_keywords,
        "strengths": strengths,
        "weaknesses": weaknesses or ["No major weakness detected by the rule-based matcher."],
        "suggestions": suggestions or ["Keep tailoring bullets to mirror the role's core responsibilities."],
    }
