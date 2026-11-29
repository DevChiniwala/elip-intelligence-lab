"""Executed synthetic evaluation, never a claim about real hiring outcomes."""

import math
from datetime import datetime, time
from time import perf_counter

from sqlalchemy.orm import Session

from app import applications, introduction_evaluations, matching, memory, memory_evaluations, vocabulary
from app.agents import CANONICAL, extract_demo
from app.db import uid
from app.models import EvaluationResult, EvaluationRun
from app.schemas import ApplicationInput, PreferenceInput, PreviewInput, TransitionInput
from app.seed import ANCHOR, PROFILE, seed

EXTRACTION_CASES = [
    (CANONICAL, {"preferred_roles", "company_stage", "work_location", "dealbreakers"}),
    ("Remote only", {"work_location"}),
    ("I am open to Bengaluru", {"work_location"}),
    ("Full-time only", {"employment_type"}),
    ("I need a minimum 24 LPA", {"compensation"}),
    ("I want established companies only", {"company_stage"}),
    ("I enjoy python and pytorch", {"technical_interests"}),
    ("I want to own agent infrastructure", {"responsibilities"}),
    ("I need sponsorship", {"work_authorization"}),
    ("I want to be a technical lead", {"aspirations"}),
    ("Maybe remote or somewhere else", set()),
    ("I want fintech", {"industry"}),
]
# Engineer-authored relevance judgments for one fixed synthetic career query. Not independent human assessment.
QRELS = {
    "syn-030": 3,
    "syn-060": 3,
    "syn-090": 3,
    "syn-002": 2,
    "syn-032": 2,
    "syn-062": 2,
    "syn-092": 2,
    "syn-001": 1,
    "syn-031": 1,
    "syn-061": 1,
    "syn-091": 1,
    "syn-003": 1,
    "syn-033": 1,
}


def evidence_supported(evidence: dict, job: dict, prefs: list[dict], profile: dict) -> bool:
    """Check claim content as well as reference identity against actual source fields."""
    reference = evidence["reference"]
    if reference.startswith("profile:skills:"):
        skill = reference.removeprefix("profile:skills:")
        return (
            skill in profile["skills"]
            and any(
                vocabulary.equivalent_overlap(skill, required)
                and evidence["claim"] == f"Shared skill: {required}"
                for required in job["required_skills"]
            )
            and evidence["job_reference"] == f"job:{job['id']}:required_skills"
        )
    pref = next((p for p in prefs if reference == f"preference:{p.get('id', p['category'])}"), None)
    if pref:
        value = evidence["claim"].removeprefix("Stated interest overlaps: ")
        return (
            value in pref["value"]
            and value in matching.job_text(job).lower()
            and evidence["job_reference"] == f"job:{job['id']}:description"
        )
    return False


def relevance_metrics(results: list[dict]) -> dict:
    ids = [r["job"]["id"] for r in results]
    relevant = {k for k, value in QRELS.items() if value >= 2}
    dcg = sum((2 ** QRELS.get(k, 0) - 1) / math.log2(i + 2) for i, k in enumerate(ids[:10]))
    ideal = sum(
        (2**grade - 1) / math.log2(i + 2) for i, grade in enumerate(sorted(QRELS.values(), reverse=True)[:10])
    )
    return {
        "precision_at_5": sum(k in relevant for k in ids[:5]) / 5,
        "recall_at_10": len(set(ids[:10]) & relevant) / len(relevant),
        "ndcg_at_10": dcg / ideal if ideal else 0,
    }


def run(session: Session, user_id: str) -> dict:
    start = perf_counter()
    tp = fp = fn = 0
    for text, expected in EXTRACTION_CASES:
        extracted = {p.category for p in extract_demo(text).preferences}
        tp += len(extracted & expected)
        fp += len(extracted - expected)
        fn += len(expected - extracted)
    extraction = {
        "precision": tp / (tp + fp) if tp + fp else 0,
        "recall": tp / (tp + fn) if tp + fn else 0,
        "cases": len(EXTRACTION_CASES),
        "unit": "category presence, not value-level accuracy",
    }
    # Domain probes are rolled back; evaluating does not change the candidate's memory or tracker.
    sandbox = session.begin_nested()
    audit_user = f"eval-{uid()}"
    seed(session, audit_user)
    preferences = memory.apply(session, audit_user, extract_demo(CANONICAL).preferences, 0)
    retrieval_start = perf_counter()
    jobs, _, retrieved = matching.inputs(session, audit_user, "Applied AI agent infrastructure python")
    # Keep the original qrels denominator fixed when the interactive corpus grows.
    jobs = [job for job in jobs if job["id"].startswith("syn-") and not job["id"].startswith("syn-v3-")]
    retrieved = matching.native_retrieval(session, "Applied AI agent infrastructure python", jobs)
    retrieval_ms = (perf_counter() - retrieval_start) * 1000
    systems = []
    # Freshness must not drift when a reviewer repeats the fixture on a later date.
    fixture_clock = datetime.combine(ANCHOR, time(12))
    for mode, name in [
        ("lexical", "Baseline A · lexical"),
        ("hybrid", "Baseline B · hybrid + hard filters"),
        ("proposed", "Temporal memory + personal reranking"),
    ]:
        result = matching.rank(
            jobs,
            preferences,
            PROFILE,
            "Applied AI agent infrastructure python",
            retrieved,
            mode=mode,
            clock=fixture_clock,
        )
        violations = sum(bool(matching.constraints(r["job"], preferences)[1]) for r in result["results"][:10])
        claims = [e for row in result["results"][:10] for e in row["explanation"]["evidence"]]
        supported = sum(
            evidence_supported(e, row["job"], preferences, PROFILE)
            for row in result["results"][:10]
            for e in row["explanation"]["evidence"]
        )
        systems.append(
            {
                "name": name,
                **relevance_metrics(result["results"]),
                "hard_constraint_violation_rate": violations / max(1, len(result["results"][:10])),
                "explanation_evidence_support": supported / len(claims) if claims else None,
                "evidence_claims": len(claims),
                "eligible_count": result["eligible_count"],
                "ranking_ms": result["ranking_ms"],
            }
        )
    before = memory.active(session, audit_user)
    proposed = PreferenceInput(
        category="work_location",
        value=["remote", "bengaluru"],
        constraint_type="hard",
        source_text="Remote or Bengaluru",
    )
    preview = matching.preview(session, audit_user, PreviewInput(changes=[proposed], expected_revision=1))
    isolated = before == memory.active(session, audit_user)
    matching.commit(session, audit_user, preview["id"])
    location = next(p for p in memory.active(session, audit_user) if p["category"] == "work_location")
    hist = memory.history(session, audit_user, location["id"])
    app = applications.create(session, audit_user, ApplicationInput(job_id="syn-030"))
    for stage in ["preparing", "applied", "interviewing", "offer"]:
        app = applications.transition(
            session,
            audit_user,
            app["id"],
            TransitionInput(new_status=stage, expected_version=app["version"], idempotency_key=uid()),
        )
    probes = {
        "preview_isolation": isolated,
        "preference_update": location["value"] == ["remote", "bengaluru"],
        "temporal_history": len(hist) == 2,
        "application_transitions": app["status"] == "offer",
    }
    memory_v3 = memory_evaluations.run(session)
    follow_ups = introduction_evaluations.run(session, audit_user, app["id"])
    sandbox.rollback()
    data = {
        "fixture_version": "synthetic-v1",
        "fixture_clock": fixture_clock.isoformat(),
        "corpus_size": len(jobs),
        "query_count": 1,
        "qrels_count": len(QRELS),
        "extraction": extraction,
        "memory_v3": memory_v3,
        "follow_ups": follow_ups,
        "systems": systems,
        "reliability_probes": probes,
        "probe_success_rate": sum(probes.values()) / len(probes),
        "application_transition_success_rate": int(probes["application_transitions"]),
        "preference_update_accuracy": int(probes["preference_update"]),
        "retrieval_ms": round(retrieval_ms, 2),
        "end_to_end_ms": round((perf_counter() - start) * 1000, 2),
        "limitations": [
            "One synthetic query; 13 engineer-authored graded relevance judgments; unlabelled jobs count as nonrelevant.",
            "Category extraction metrics cover 12 scripted statements; they do not measure open-domain language understanding.",
            "Evidence support checks references produced by deterministic templates, not free-form LLM faithfulness.",
            "Persistence across independent database sessions and concurrent updates are verified by pytest, not this probe.",
            "No live provider evaluation or cross-encoder benchmark. No claim of real-world hiring lift.",
        ],
    }
    row = EvaluationRun(user_id=user_id, data=data)
    session.add(row)
    session.flush()
    for name, value in [
        ("extraction", extraction),
        ("retrieval", {"systems": systems}),
        ("reliability", probes),
    ]:
        session.add(EvaluationResult(run_id=row.id, suite=name, data=value))
    return {"id": row.id, "created_at": row.created_at.isoformat(), **data}
