"""Execute original synthetic measurement fixtures. Does not contact a vendor."""

import hashlib
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services/api"))
from app.research_metrics import (
    ObservedJob,
    audit_structured_claims,
    evaluate_observations,
)

fixture_path = ROOT / "datasets/research/synthetic_observations.json"
fixture = json.loads(fixture_path.read_text())
report = {
    "executed_at": datetime.now(UTC).isoformat(),
    "subject": fixture["subject"],
    "fixture_sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
    "synthetic_metrics": evaluate_observations(
        [ObservedJob(**item) for item in fixture["jobs"]],
        k=fixture["k"],
        observed_on=date.fromisoformat(fixture["observed_on"]),
    ),
    "faithful_resume": audit_structured_claims(
        fixture["resume_original"], fixture["resume_faithful"]
    ),
    "inflated_resume": audit_structured_claims(
        fixture["resume_original"], fixture["resume_inflated"]
    ),
    "vendor_measurements": {
        "subject": "elip_authenticated_product",
        "status": "not_executed_access_blocked",
        "recommendation_cohorts": 0,
        "precision_at_5": None,
        "hard_constraint_violation_rate": None,
        "response_latency_ms": None,
    },
    "limitations": [
        "Synthetic metric calculation is not Elip performance.",
        "Structured resume facts and labels were authored by the coding agent, without independent human adjudication; natural-language extraction is not evaluated.",
        "No live recommendation cohort or authenticated baseline was available.",
    ],
}
output = ROOT / "evals/research-metrics.json"
output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2))
