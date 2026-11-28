"""Offline product-observation metrics; unavailable evidence never becomes a perfect score."""

from datetime import date

from pydantic import Field

from app.schemas import Input


class ObservedJob(Input):
    canonical_id: str = Field(min_length=1, max_length=100)
    relevant: bool | None = None
    hard_constraint_pass: bool | None = None
    preference_adherence: bool | None = None
    explanation_claims: list[bool | None] = Field(default_factory=list)
    posted_date: date | None = None
    expired: bool | None = None


def ratio(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def evaluate_observations(jobs: list[ObservedJob], *, k: int, observed_on: date) -> dict:
    if k < 1:
        raise ValueError("K must be positive.")
    top = jobs[:k]
    relevant = [job.relevant for job in top if job.relevant is not None]
    constraints = [job.hard_constraint_pass for job in top if job.hard_constraint_pass is not None]
    adherence = [job.preference_adherence for job in top if job.preference_adherence is not None]
    claims = [claim for job in top for claim in job.explanation_claims]
    known_claims = [claim for claim in claims if claim is not None]
    ages = [(observed_on - job.posted_date).days for job in top if job.posted_date]
    return {
        "k": k,
        "returned": len(top),
        "precision_at_k": ratio(sum(relevant), k) if len(relevant) == k else None,
        "relevance_labels": len(relevant),
        "hard_constraint_violations": constraints.count(False),
        "assessable_hard_constraints": len(constraints),
        "known_hard_constraint_violation_rate": ratio(constraints.count(False), len(constraints)),
        "hard_constraint_unknown_rate": ratio(len(top) - len(constraints), len(top)),
        "preference_adherence": ratio(sum(adherence), len(adherence)),
        "preference_assessable": len(adherence),
        "duplicate_recommendation_rate": ratio(len(top) - len({job.canonical_id for job in top}), len(top)),
        "explanation_evidence_support": ratio(sum(known_claims), len(known_claims)),
        "explanation_claims_assessed": len(known_claims),
        "explanation_claims_unknown": claims.count(None),
        "known_expired_jobs": sum(job.expired is True for job in top),
        "posting_dates_available": len(ages),
        "posting_older_than_30_days": sum(age > 30 for age in ages),
        "future_posting_dates": sum(age < 0 for age in ages),
        "response_latency_ms": None,
    }


def audit_structured_claims(original: list[dict], tailored: list[dict]) -> dict:
    """Compare supplied structured facts; this is not natural-language factuality inference."""
    sources = {item["id"]: item for item in original}
    changes = []
    for claim in tailored:
        source = sources.get(claim.get("source_id"))
        if source is None:
            changes.append({"source_id": claim.get("source_id"), "field": "unsupported_source"})
            continue
        for field in ["employer", "role", "metric", "value", "unit", "qualifier"]:
            if source.get(field) != claim.get(field):
                changes.append({"source_id": claim["source_id"], "field": field})
    return {"claims_checked": len(tailored), "factual_changes": changes, "passed": not changes}
