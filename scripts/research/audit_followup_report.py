"""Validate user-reported evidence without turning it into a firsthand finding."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "datasets/research/followup_introduction_report.json"


def audit(report):
    expected = {
        "schema_version",
        "issue_id",
        "title",
        "evidence_class",
        "reported_on",
        "observed_at",
        "independently_verified",
        "proposed_priority",
        "feature",
        "reported_attempts",
        "initial_state",
        "intent",
        "expected",
        "reported_actual",
        "verbatim_error",
        "evidence_refs",
        "verified_backend_root_cause",
        "hypotheses",
        "product_failure_rate",
        "audit_case_count_delta",
        "limitations",
    }
    if set(report) != expected:
        raise ValueError("Missing fields or unapproved raw evidence fields.")
    if (
        report["issue_id"] != "INTRO-05"
        or report["evidence_class"] != "user_reported"
        or report["independently_verified"] is not False
    ):
        raise ValueError(
            "This supplement is user-reported, not independently observed."
        )
    if any(
        report[key] is not None
        for key in [
            "observed_at",
            "verbatim_error",
            "verified_backend_root_cause",
            "product_failure_rate",
        ]
    ):
        raise ValueError(
            "Unsupported occurrence, error quote, root cause or rate must remain unknown."
        )
    if (
        report["reported_attempts"] != 3
        or report["audit_case_count_delta"] != 0
        or report["evidence_refs"]
    ):
        raise ValueError("Do not fabricate assessed cases or screenshot evidence.")
    if len(report["hypotheses"]) != 5 or not report["limitations"]:
        raise ValueError("Preserve the reported hypotheses and limitations.")
    return {
        "issue_id": report["issue_id"],
        "classification": "user_reported",
        "reported_attempts": 3,
        "independently_verified": False,
        "prior_audit_case_count_delta": 0,
        "product_failure_rate": None,
    }


if __name__ == "__main__":
    print(json.dumps(audit(json.loads(REPORT.read_text(encoding="utf-8")))))
