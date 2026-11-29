"""Review deterministic edits to supplied facts; never infer new qualifications."""

from copy import deepcopy

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db import owned
from app.errors import DomainError
from app.models import Job, Profile, ResumeReview
from app.research_metrics import audit_structured_claims
from app.schemas import ResumeDecisionInput

SYNTHETIC_CLAIM = {
    "id": "synthetic-retrieval-benchmark",
    "employer": "Synthetic Systems Lab",
    "role": "AI Engineer",
    "metric": "retrieval latency reduction",
    "value": "35",
    "unit": "ms",
    "qualifier": "offline synthetic benchmark",
}


def skill_proposal(skills: list[str], required: list[str]) -> str:
    relevant = [skill for skill in skills if skill in required]
    other = [skill for skill in skills if skill not in required]
    return (
        f"Relevant to this role: {', '.join(relevant) if relevant else 'no listed requirements overlap'}. "
        f"Other supplied skills: {', '.join(other) if other else 'none'}."
    )


def view(row: ResumeReview) -> dict:
    return {"id": row.id, "version": row.version, "created_at": row.created_at.isoformat(), **row.data}


def recent(session: Session, user_id: str) -> list[dict]:
    return [
        {
            "id": row.id,
            "version": row.version,
            "created_at": row.created_at.isoformat(),
            "job": row.data["job"],
            "reviewed": sum(c["decision"] != "pending" for c in row.data["changes"]),
            "change_count": len(row.data["changes"]),
        }
        for row in session.scalars(
            select(ResumeReview)
            .where(ResumeReview.user_id == user_id)
            .order_by(ResumeReview.created_at.desc())
            .limit(30)
        )
    ]


def create(session: Session, user_id: str, job_id: str) -> dict:
    job = session.get(Job, job_id)
    if job is None:
        raise DomainError(404, "not_found", "Choose an existing synthetic opportunity.")
    profile = session.get(Profile, user_id).data
    if not profile.get("synthetic") or not job.data.get("synthetic"):
        raise DomainError(
            422, "synthetic_only", "This deterministic review lab supports synthetic profiles and jobs only."
        )
    required = job.data["required_skills"]
    skills = profile["skills"]
    source_claim = deepcopy(SYNTHETIC_CLAIM)
    proposed_claim = {
        "source_id": source_claim["id"],
        **{key: value for key, value in source_claim.items() if key != "id"},
    }
    source_benchmark = (
        "Reduced retrieval latency by 35 ms in an offline synthetic benchmark at Synthetic Systems Lab."
    )
    proposed_benchmark = "Measured a 35 ms retrieval latency reduction at Synthetic Systems Lab in an offline synthetic benchmark."
    changes = [
        {
            "id": "summary",
            "label": "Make the target role explicit",
            "original": profile["summary"],
            "suggested": f"Target role: {job.title}. {profile['summary']}",
            "reason": "Names the target role as an aspiration, not as employment or a new qualification.",
            "source_reference": "profile:summary",
            "decision": "pending",
        },
        {
            "id": "skills",
            "label": "Lead with existing relevant skills",
            "original": ", ".join(skills),
            "suggested": skill_proposal(skills, required),
            "reason": "Reorders supplied skills only. Missing job requirements are not added.",
            "source_reference": "profile:skills",
            "decision": "pending",
        },
        {
            "id": "benchmark",
            "label": "Keep the metric and its scope",
            "original": source_benchmark,
            "suggested": proposed_benchmark,
            "reason": "Retains retrieval scope, 35 ms and the offline synthetic benchmark qualifier.",
            "source_reference": "fixture:synthetic-retrieval-benchmark",
            "decision": "pending",
            "original_claims": [source_claim],
            "suggested_claims": [proposed_claim],
        },
    ]
    row = ResumeReview(
        user_id=user_id,
        data={
            "synthetic": True,
            "method": "deterministic_templates_with_supplied_structured_facts",
            "candidate_name": profile["name"],
            "job": job.data,
            "source_skills": skills,
            "missing_skills": [s for s in required if s not in skills],
            "changes": changes,
            "limitation": "This is a synthetic review fixture, not resume parsing or unrestricted LLM tailoring. "
            "Fact checks compare supplied structured annotations and closed templates, not arbitrary prose.",
        },
    )
    session.add(row)
    session.flush()
    return detail(session, user_id, row.id)


def guard(change: dict, data: dict) -> dict:
    if change["id"] == "benchmark":
        return audit_structured_claims(change["original_claims"], change["suggested_claims"])
    if change["id"] == "skills":
        passed = change["suggested"] == skill_proposal(data["source_skills"], data["job"]["required_skills"])
        return {
            "passed": passed,
            "claims_checked": 0,
            "factual_changes": [] if passed else [{"field": "skills"}],
        }
    # The only summary transformation is this closed target-role prefix.
    passed = change["suggested"] == f"Target role: {data['job']['title']}. {change['original']}"
    return {
        "passed": passed,
        "claims_checked": 0,
        "factual_changes": [] if passed else [{"field": "summary"}],
    }


def detail(session: Session, user_id: str, review_id: str) -> dict:
    row = owned(session, ResumeReview, review_id, user_id)
    result = deepcopy(view(row))
    result["changes"] = [{**change, "guard": guard(change, row.data)} for change in row.data["changes"]]
    result["reviewed"] = sum(c["decision"] != "pending" for c in result["changes"])
    result["export_ready"] = result["reviewed"] == len(result["changes"])
    return result


def decide(session: Session, user_id: str, review_id: str, body: ResumeDecisionInput) -> dict:
    row = owned(session, ResumeReview, review_id, user_id)
    data = deepcopy(row.data)
    change = next((c for c in data["changes"] if c["id"] == body.change_id), None)
    if change is None:
        raise DomainError(404, "not_found", "This proposed change was not found.")
    if body.decision == "apply" and not guard(change, data)["passed"]:
        raise DomainError(
            409, "unsupported_claim", "The supplied facts do not support this edit. Keep the source instead."
        )
    change["decision"] = body.decision
    updated = session.execute(
        update(ResumeReview)
        .where(
            ResumeReview.id == row.id,
            ResumeReview.user_id == user_id,
            ResumeReview.version == body.expected_version,
        )
        .values(data=data, version=body.expected_version + 1)
        .execution_options(synchronize_session=False)
    ).rowcount
    if not updated:
        raise DomainError(409, "review_conflict", "This review changed. Refresh before deciding again.")
    session.expire(row)
    return detail(session, user_id, review_id)


def export(session: Session, user_id: str, review_id: str) -> dict:
    review = detail(session, user_id, review_id)
    if not review["export_ready"]:
        raise DomainError(409, "review_incomplete", "Decide on every proposed change before exporting.")
    for change in review["changes"]:
        if change["decision"] == "apply" and not change["guard"]["passed"]:
            raise DomainError(409, "unsupported_claim", "A selected edit no longer passes its fact guard.")
    lines = [
        f"# {review['candidate_name']} - synthetic resume",
        "",
        f"Target opportunity: {review['job']['title']} at {review['job']['company']}",
        "",
        "Independent synthetic fixture. No real employment or achievement claims.",
        "",
    ]
    for change in review["changes"]:
        lines.extend(
            [
                f"## {change['id'].title()}",
                "",
                change["suggested"] if change["decision"] == "apply" else change["original"],
                "",
            ]
        )
    return {
        "filename": "reviewed-synthetic-resume.md",
        "content_type": "text/markdown; charset=utf-8",
        "content": "\n".join(lines),
        "version": review["version"],
    }
