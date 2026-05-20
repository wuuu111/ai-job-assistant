from __future__ import annotations

from pathlib import Path
from tempfile import SpooledTemporaryFile

import pdfplumber
from docx import Document
from fastapi import HTTPException, UploadFile, status


SECTION_NAMES = [
    "summary",
    "education",
    "experience",
    "projects",
    "skills",
    "certifications",
    "awards",
]


def _read_pdf(path: str) -> str:
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages).strip()


def _read_docx(path: str) -> str:
    document = Document(path)
    return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()


def _read_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore").strip()


def extract_text_from_file(path: str) -> str:
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        return _read_pdf(path)
    if suffix == ".docx":
        return _read_docx(path)
    if suffix in {".txt", ".md"}:
        return _read_text(path)
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file type")


def parse_resume_sections(raw_text: str) -> dict:
    sections: dict[str, list[str]] = {"other": []}
    current = "other"
    for line in [part.strip() for part in raw_text.splitlines() if part.strip()]:
        normalized = line.lower().strip(":")
        if normalized in SECTION_NAMES:
            current = normalized
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)

    skills_text = " ".join(sections.get("skills", []))
    skills = [skill.strip(" .") for skill in skills_text.replace("|", ",").split(",") if skill.strip()]
    return {
        "sections": {key: "\n".join(value) for key, value in sections.items()},
        "skills": skills,
    }


def validate_resume_upload(file: UploadFile) -> None:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt", ".md"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload PDF, DOCX, TXT, or MD")


async def parse_resume_with_llm_optional(raw_text: str) -> dict | None:
    return None
