from __future__ import annotations

import re


KNOWN_SKILLS = {
    "python",
    "java",
    "javascript",
    "typescript",
    "react",
    "next.js",
    "node.js",
    "fastapi",
    "django",
    "sql",
    "postgresql",
    "mysql",
    "redis",
    "aws",
    "docker",
    "kubernetes",
    "machine learning",
    "data analysis",
    "pandas",
    "numpy",
    "pytorch",
    "tensorflow",
    "nlp",
    "llm",
    "git",
    "linux",
    "api",
}


def _sentences(text: str) -> list[str]:
    parts = re.split(r"[\n.;]+", text)
    return [part.strip(" -\t") for part in parts if len(part.strip()) > 8]


def extract_keywords(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9.+#-]{1,}", text.lower())
    stopwords = {
        "and",
        "the",
        "with",
        "for",
        "you",
        "our",
        "are",
        "will",
        "that",
        "this",
        "from",
        "have",
        "work",
        "team",
        "role",
    }
    counts: dict[str, int] = {}
    for word in words:
        if word not in stopwords and len(word) > 2:
            counts[word] = counts.get(word, 0) + 1
    return [word for word, _ in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:30]]


def parse_job_description(raw_jd: str) -> dict:
    lower = raw_jd.lower()
    found_skills = sorted(skill for skill in KNOWN_SKILLS if skill in lower)
    required: list[str] = []
    preferred: list[str] = []
    responsibilities: list[str] = []

    for sentence in _sentences(raw_jd):
        s_lower = sentence.lower()
        if any(token in s_lower for token in ["required", "must have", "minimum", "proficiency"]):
            required.extend(skill for skill in found_skills if skill in s_lower)
        if any(token in s_lower for token in ["preferred", "nice to have", "plus", "bonus"]):
            preferred.extend(skill for skill in found_skills if skill in s_lower)
        if any(token in s_lower for token in ["responsible", "build", "develop", "design", "collaborate", "analyze"]):
            responsibilities.append(sentence)

    if not required:
        required = found_skills[: max(1, min(8, len(found_skills)))]

    return {
        "required_skills": sorted(set(required)),
        "preferred_skills": sorted(set(preferred) - set(required)),
        "responsibilities": responsibilities[:12],
        "keywords": extract_keywords(raw_jd),
    }


async def parse_job_with_llm_optional(raw_jd: str) -> dict | None:
    return None
