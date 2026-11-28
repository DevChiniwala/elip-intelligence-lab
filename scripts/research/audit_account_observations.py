"""Replay sanitized UI observations offline. Never contacts Elip or reads private files."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "datasets/research/account_observations.json"
OUTPUT = ROOT / "evals/account-observations.json"


def observation_digest(raw: bytes) -> str:
    """Hash repository text with LF endings, independent of Windows checkout conversion."""
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def audit(dataset: dict) -> dict:
    if dataset.get("subject") != "elip_authenticated_product":
        raise ValueError("Expected explicitly identified product observations.")
    cohorts = []
    for cohort in dataset["search_cohorts"]:
        cards = cohort["cards"]
        if cohort["rendered_card_count"] != len(cards):
            raise ValueError("Rendered-card count must agree with the recorded cohort.")
        maximum = cohort["requested_max"]
        if not isinstance(maximum, int) or isinstance(maximum, bool) or maximum < 1:
            raise ValueError("Requested maximum must be a positive integer.")
        expected_mode = cohort["requested_work_mode"]
        assessable = [card for card in cards if card["rendered_work_mode"] is not None]
        violations = sum(card["rendered_work_mode"] != expected_mode for card in assessable)
        source_verified = [card for card in cards if card["source_verified_work_mode"] is not None]
        cohorts.append({
            "id": cohort["id"],
            "requested_max": maximum,
            "rendered_card_count": len(cards),
            "assistant_shortlist_count": cohort["assistant_shortlist_count"],
            "card_limit_excess": max(0, len(cards) - maximum),
            "card_limit_mismatch_observed": len(cards) > maximum,
            "named_constraint": f"work_mode={expected_mode}",
            "rendered_work_mode_assessable": len(assessable),
            "rendered_work_mode_violations": violations,
            "rendered_work_mode_violation_rate": round(violations / len(assessable), 4) if assessable else None,
            "rendered_work_mode_unknown": len(cards) - len(assessable),
            "source_work_mode_assessable": len(source_verified),
            "source_work_mode_violations": sum(card["source_verified_work_mode"] != expected_mode for card in source_verified),
            # Missing independent labels/identities cannot become perfect aggregate metrics.
            "precision_at_5": None,
            "all_profile_hard_constraint_violation_rate": None,
            "duplicate_recommendation_rate": None,
            "explanation_faithfulness_rate": None,
            "job_freshness_rate": None,
            "response_latency_ms": None,
            "observation_bounds_ms": {
                "first_picks": cohort["first_picks_observation_upper_bound_ms"],
                "completed_response": cohort["final_response_observation_upper_bound_ms"],
            },
            "timing_method": cohort["timing_method"],
        })
    return {
        "subject": dataset["subject"],
        "local_observation_date": dataset["local_observation_date"],
        "fresh_search_cohorts": len(cohorts),
        "cohorts": cohorts,
        "limitations": dataset["context"]["confounders"],
        "interpretation": "Descriptive replay of recorded observations; not a live vendor regression run, independent adjudication or population benchmark.",
    }


def report() -> dict:
    result = audit(json.loads(DATASET.read_text(encoding="utf-8")))
    result["dataset_sha256"] = observation_digest(DATASET.read_bytes())
    result["dataset_digest_format"] = "SHA-256 of UTF-8 dataset with LF line endings"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the committed replay and cropped-image hashes.")
    args = parser.parse_args()
    result = report()
    if args.check:
        if json.loads(OUTPUT.read_text(encoding="utf-8")) != result:
            raise SystemExit("Account observation replay is stale; regenerate and review it.")
        folder = ROOT / "docs/evidence/elip-2026-11-29"
        manifest = json.loads((folder / "screenshot-manifest.json").read_text(encoding="utf-8"))
        for entry in manifest:
            filename = entry["file"]
            if Path(filename).name != filename:
                raise SystemExit("Evidence paths must be local filenames.")
            digest = hashlib.sha256((folder / filename).read_bytes()).hexdigest()
            if digest != entry["published_sha256"]:
                raise SystemExit(f"Cropped evidence hash mismatch: {filename}")
        print(f"Verified {len(result['cohorts'])} recorded cohorts and {len(manifest)} cropped evidence hashes; no live requests.")
    else:
        OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
