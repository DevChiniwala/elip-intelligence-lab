from datetime import date

import pytest

from app.research_metrics import ObservedJob, audit_structured_claims, evaluate_observations


def test_unexecuted_experiments_have_null_scores():
    result = evaluate_observations([], k=5, observed_on=date(2026, 11, 28))
    assert result["precision_at_k"] is None
    assert result["known_hard_constraint_violation_rate"] is None
    assert result["explanation_evidence_support"] is None
    assert result["duplicate_recommendation_rate"] is None


def test_unknowns_do_not_become_constraint_passes_or_supported_claims():
    jobs = [
        ObservedJob(
            canonical_id="a",
            relevant=True,
            hard_constraint_pass=False,
            explanation_claims=[True, False, None],
        ),
        ObservedJob(canonical_id="a"),
    ]
    result = evaluate_observations(jobs, k=2, observed_on=date(2026, 11, 28))
    assert result["precision_at_k"] is None
    assert result["known_hard_constraint_violation_rate"] == 1
    assert result["hard_constraint_unknown_rate"] == 0.5
    assert result["duplicate_recommendation_rate"] == 0.5
    assert result["explanation_evidence_support"] == 0.5
    assert result["explanation_claims_unknown"] == 1


def test_precision_and_freshness_denominators():
    jobs = [
        ObservedJob(canonical_id="a", relevant=True, posted_date=date(2026, 10, 1), expired=True),
        ObservedJob(canonical_id="b", relevant=False, posted_date=date(2026, 12, 1)),
    ]
    result = evaluate_observations(jobs, k=2, observed_on=date(2026, 11, 28))
    assert result["precision_at_k"] == 0.5
    assert (
        result["known_expired_jobs"]
        == result["posting_older_than_30_days"]
        == result["future_posting_dates"]
        == 1
    )
    assert evaluate_observations(jobs, k=5, observed_on=date(2026, 11, 28))["precision_at_k"] is None
    with pytest.raises(ValueError):
        evaluate_observations(jobs, k=0, observed_on=date.today())


def test_resume_metric_role_and_qualifier_changes_are_detected():
    source = {"id": "x", "role": "contributor", "value": 18, "qualifier": "benchmark"}
    faithful = {**source, "source_id": "x"}
    assert audit_structured_claims([source], [faithful])["passed"]
    inflated = {**faithful, "role": "lead", "value": 40, "qualifier": "production"}
    assert {
        change["field"] for change in audit_structured_claims([source], [inflated])["factual_changes"]
    } == {"role", "value", "qualifier"}
    assert not audit_structured_claims([source], [{"source_id": "invented"}])["passed"]
