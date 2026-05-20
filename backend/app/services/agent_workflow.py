from __future__ import annotations

from time import perf_counter
from typing import Any, Callable, TypedDict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.agent import AgentArtifact, AgentRun, AgentStep
from app.models.application import Application
from app.models.job import Job
from app.models.match_report import MatchReport
from app.models.resume import Resume
from app.services.agent_fetcher import company_from_url, extract_job_text, fetch_public_html
from app.services.jd_parser import parse_job_description
from app.services.matching_service import compute_match


class AgentState(TypedDict, total=False):
    run_id: str
    user_id: str
    resume_id: str
    job_urls: list[str]
    resume_loaded: bool
    fetched: list[dict]
    extracted: list[dict]
    candidates: list[dict]
    selected_candidate_ids: list[str]
    created_application_ids: list[str]


def _create_step(
    db: Session,
    run: AgentRun,
    node_name: str,
    status: str,
    input_summary: dict | None = None,
    output_summary: dict | None = None,
    latency_ms: int | None = None,
    error_message: str | None = None,
) -> None:
    db.add(
        AgentStep(
            agent_run_id=run.id,
            user_id=run.user_id,
            node_name=node_name,
            status=status,
            input_summary=input_summary or {},
            output_summary=output_summary or {},
            latency_ms=latency_ms,
            error_message=error_message,
        )
    )


def _replace_artifact(db: Session, run: AgentRun, artifact_type: str, name: str, data: dict) -> AgentArtifact:
    existing = db.scalar(
        select(AgentArtifact).where(
            AgentArtifact.agent_run_id == run.id,
            AgentArtifact.user_id == run.user_id,
            AgentArtifact.type == artifact_type,
        )
    )
    if existing:
        existing.name = name
        existing.data = data
        return existing
    artifact = AgentArtifact(agent_run_id=run.id, user_id=run.user_id, type=artifact_type, name=name, data=data)
    db.add(artifact)
    return artifact


def _run_node(node_name: str, state: AgentState, handler: Callable[[Session, AgentRun, AgentState], dict]) -> dict:
    started = perf_counter()
    db = SessionLocal()
    try:
        run = db.scalar(select(AgentRun).where(AgentRun.id == state["run_id"], AgentRun.user_id == state["user_id"]))
        if run is None:
            raise RuntimeError("Agent run not found")
        _create_step(
            db,
            run,
            node_name=node_name,
            status="running",
            input_summary={"urls": len(state.get("job_urls", [])), "candidates": len(state.get("candidates", []))},
        )
        db.commit()
        output = handler(db, run, state)
        latency_ms = int((perf_counter() - started) * 1000)
        _create_step(
            db,
            run,
            node_name=node_name,
            status="success",
            output_summary={key: len(value) if isinstance(value, list) else value for key, value in output.items()},
            latency_ms=latency_ms,
        )
        db.commit()
        return output
    except Exception as exc:
        db.rollback()
        run = db.scalar(select(AgentRun).where(AgentRun.id == state["run_id"], AgentRun.user_id == state["user_id"]))
        if run:
            _create_step(
                db,
                run,
                node_name=node_name,
                status="failed",
                latency_ms=int((perf_counter() - started) * 1000),
                error_message=str(exc)[:1000],
            )
            run.status = "failed"
            run.error_message = str(exc)[:2000]
            db.commit()
        raise
    finally:
        db.close()


def _load_resume(db: Session, run: AgentRun, state: AgentState) -> dict:
    resume = db.scalar(select(Resume.id).where(Resume.id == run.resume_id, Resume.user_id == run.user_id))
    if resume is None:
        raise RuntimeError("Resume not found")
    return {"resume_loaded": True}


def _fetch_job_urls(db: Session, run: AgentRun, state: AgentState) -> dict:
    results = []
    for url in state["job_urls"]:
        result = fetch_public_html(url)
        results.append(
            {
                "url": result.url,
                "status": result.status,
                "html": result.html,
                "error_message": result.error_message,
            }
        )
    safe_results = [{key: value for key, value in item.items() if key != "html"} for item in results]
    _replace_artifact(db, run, "fetch_results", "URL fetch results", {"items": safe_results})
    return {"fetched": results}


def _extract_job_descriptions(db: Session, run: AgentRun, state: AgentState) -> dict:
    extracted = []
    for item in state.get("fetched", []):
        if item["status"] != "success" or not item.get("html"):
            extracted.append({**item, "status": "needs_manual_jd", "raw_jd": "", "title": "Manual JD needed"})
            continue
        parsed = extract_job_text(item["html"])
        if len(parsed["raw_jd"]) < 200:
            extracted.append({**item, "status": "needs_manual_jd", "raw_jd": parsed["raw_jd"], "title": parsed["title"]})
            continue
        extracted.append(
            {
                "url": item["url"],
                "status": "success",
                "title": parsed["title"][:255],
                "raw_jd": parsed["raw_jd"],
            }
        )
    _replace_artifact(
        db,
        run,
        "extracted_jobs",
        "Extracted job descriptions",
        {"items": [{key: value for key, value in item.items() if key != "raw_jd"} for item in extracted]},
    )
    return {"extracted": extracted}


def _parse_and_match_jobs(db: Session, run: AgentRun, state: AgentState) -> dict:
    resume = db.scalar(select(Resume).where(Resume.id == run.resume_id, Resume.user_id == run.user_id))
    if resume is None:
        raise RuntimeError("Resume not found")
    candidates = []
    for item in state.get("extracted", []):
        if item["status"] != "success":
            candidates.append(
                {
                    "candidate_id": item["url"],
                    "url": item["url"],
                    "status": item["status"],
                    "error_message": item.get("error_message") or "Could not extract enough JD text",
                    "priority": "Needs manual JD",
                    "priority_score": 0,
                    "suggestions": ["Paste the job description manually before matching this role."],
                }
            )
            continue
        parsed = parse_job_description(item["raw_jd"])
        job = Job(
            user_id=run.user_id,
            company_name=company_from_url(item["url"]),
            job_title=item["title"][:255] or "Imported Job",
            location=None,
            job_url=item["url"],
            raw_jd=item["raw_jd"],
            parsed_json=parsed,
            required_skills=parsed["required_skills"],
            preferred_skills=parsed["preferred_skills"],
            responsibilities=parsed["responsibilities"],
        )
        db.add(job)
        db.flush()
        match = compute_match(resume, job)
        report = MatchReport(user_id=run.user_id, resume_id=resume.id, job_id=job.id, **match)
        db.add(report)
        missing_count = len(match["missing_keywords"])
        priority_score = round(float(match["match_score"]) - min(20, missing_count * 1.5), 2)
        priority = "High" if priority_score >= 75 else "Medium" if priority_score >= 55 else "Low"
        candidates.append(
            {
                "candidate_id": job.id,
                "job_id": job.id,
                "url": item["url"],
                "status": "ready",
                "company_name": job.company_name,
                "job_title": job.job_title,
                "match_score": match["match_score"],
                "priority_score": priority_score,
                "priority": priority,
                "missing_keywords": match["missing_keywords"],
                "strengths": match["strengths"],
                "weaknesses": match["weaknesses"],
                "suggestions": match["suggestions"],
            }
        )
    return {"candidates": candidates}


def _rank_jobs(db: Session, run: AgentRun, state: AgentState) -> dict:
    candidates = sorted(
        state.get("candidates", []),
        key=lambda item: (item.get("status") == "ready", item.get("priority_score", 0)),
        reverse=True,
    )
    ready_count = len([item for item in candidates if item.get("status") == "ready"])
    run.summary = {
        "total_urls": len(state.get("job_urls", [])),
        "ready_count": ready_count,
        "failed_count": len(candidates) - ready_count,
        "top_priority": candidates[0].get("priority") if candidates else None,
    }
    _replace_artifact(db, run, "ranking", "Ranked job opportunities", {"candidates": candidates})
    return {"candidates": candidates}


def _prepare_review_artifact(db: Session, run: AgentRun, state: AgentState) -> dict:
    candidates = state.get("candidates", [])
    ready_candidates = [item for item in candidates if item.get("status") == "ready"]
    _replace_artifact(
        db,
        run,
        "pending_confirmation",
        "Pending application confirmations",
        {"candidates": ready_candidates},
    )
    run.status = "waiting_for_review"
    return {"candidates": candidates}


def _build_graph():
    from langgraph.graph import END, START, StateGraph

    graph = StateGraph(AgentState)
    graph.add_node("load_resume", lambda state: _run_node("load_resume", state, _load_resume))
    graph.add_node("fetch_job_urls", lambda state: _run_node("fetch_job_urls", state, _fetch_job_urls))
    graph.add_node(
        "extract_job_descriptions",
        lambda state: _run_node("extract_job_descriptions", state, _extract_job_descriptions),
    )
    graph.add_node("parse_jobs", lambda state: _run_node("parse_jobs", state, _parse_and_match_jobs))
    graph.add_node("rank_jobs", lambda state: _run_node("rank_jobs", state, _rank_jobs))
    graph.add_node("prepare_review_artifact", lambda state: _run_node("prepare_review_artifact", state, _prepare_review_artifact))
    graph.add_edge(START, "load_resume")
    graph.add_edge("load_resume", "fetch_job_urls")
    graph.add_edge("fetch_job_urls", "extract_job_descriptions")
    graph.add_edge("extract_job_descriptions", "parse_jobs")
    graph.add_edge("parse_jobs", "rank_jobs")
    graph.add_edge("rank_jobs", "prepare_review_artifact")
    graph.add_edge("prepare_review_artifact", END)
    return graph.compile()


def execute_batch_job_triage(run_id: str) -> None:
    db = SessionLocal()
    try:
        run = db.scalar(select(AgentRun).where(AgentRun.id == run_id))
        if run is None:
            return
        run.status = "running"
        run.error_message = None
        db.commit()
        graph = _build_graph()
        state: AgentState = {
            "run_id": run.id,
            "user_id": run.user_id,
            "resume_id": run.resume_id,
            "job_urls": list(run.input_json.get("job_urls", [])),
        }
        graph.invoke(state, config={"configurable": {"thread_id": run.thread_id}})
    except Exception as exc:
        db.rollback()
        run = db.scalar(select(AgentRun).where(AgentRun.id == run_id))
        if run:
            run.status = "failed"
            run.error_message = str(exc)[:2000]
            db.commit()
    finally:
        db.close()


def confirm_agent_run(db: Session, run: AgentRun, candidate_ids: list[str]) -> list[Application]:
    artifact = db.scalar(
        select(AgentArtifact).where(
            AgentArtifact.agent_run_id == run.id,
            AgentArtifact.user_id == run.user_id,
            AgentArtifact.type == "pending_confirmation",
        )
    )
    candidates = (artifact.data.get("candidates", []) if artifact else [])
    selected = [item for item in candidates if item.get("candidate_id") in set(candidate_ids)]
    created: list[Application] = []
    for item in selected:
        job_id = item.get("job_id")
        if not job_id:
            continue
        existing = db.scalar(
            select(Application).where(Application.user_id == run.user_id, Application.job_id == str(job_id))
        )
        if existing:
            created.append(existing)
            continue
        application = Application(user_id=run.user_id, job_id=str(job_id), status="saved", notes=item.get("priority"))
        db.add(application)
        db.flush()
        created.append(application)
    run.status = "confirmed"
    run.summary = {**(run.summary or {}), "confirmed_count": len(created)}
    _replace_artifact(
        db,
        run,
        "confirmation_result",
        "Confirmed applications",
        {"candidate_ids": candidate_ids, "application_ids": [application.id for application in created]},
    )
    return created
