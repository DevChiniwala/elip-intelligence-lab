"""Validate the sanitized live-audit ledger and replay an independent scope regression."""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "datasets/research/deep_memory_audit.json"
OUTPUT = ROOT / "evals/deep-memory-audit.json"
SCOPE_FIXTURE = ROOT / "datasets/research/claim_scope_regression.json"
STATUSES = {"pass", "fail", "inconclusive", "unsupported", "blocked"}
CASE_KEYS = {"id", "title", "group", "expected", "status", "actual", "evidence_ids", "limitations", "issue_ids"}
ROOT_KEYS = {"schema_version", "subject", "observed_on_local", "timezone", "evidence_window_utc", "case_count", "account_count", "browser_channel", "scope", "cases", "evidence", "observations", "sources", "privacy", "limits"}
EXPECTED_IDS = {f"M{i:02}" for i in range(1, 37)} | {f"F{i:02}" for i in range(1, 19)}


def text_digest(raw: bytes) -> str:
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def audit(dataset: dict) -> dict:
    if dataset.get("subject") != "elip_authorized_live_product_deep_audit":
        raise ValueError("Wrong audit subject.")
    if set(dataset) - ROOT_KEYS:
        raise ValueError("Public projection contains unapproved root fields.")
    cases = dataset["cases"]
    ids = [case["id"] for case in cases]
    if dataset["case_count"] != 54 or len(ids) != 54 or len(set(ids)) != 54 or set(ids) != EXPECTED_IDS:
        raise ValueError("Expected all 54 unique case IDs.")
    evidence = {item["id"]: item for item in dataset["evidence"]}
    for item in evidence.values():
        if not re.fullmatch(r"[0-9a-f]{64}", item["private_source_sha256"]):
            raise ValueError("Evidence digest must be SHA-256.")
    issue_cases = {}
    for case in cases:
        if set(case) != CASE_KEYS:
            raise ValueError("Public case contains missing or unapproved fields.")
        if case["status"] not in STATUSES:
            raise ValueError("Unknown or unfinished case status.")
        if not case["actual"] or (
            not case["limitations"] and case["status"] in {"inconclusive", "unsupported", "blocked"}
        ):
            raise ValueError("Unresolved cases must explain their limitation.")
        if case["status"] in {"pass", "fail"} and not case["evidence_ids"]:
            raise ValueError("A pass/fail needs evidence.")
        if any(ref not in evidence for ref in case["evidence_ids"]):
            raise ValueError("Case references unknown evidence.")
        if case["status"] == "fail" and not case["issue_ids"]:
            raise ValueError("A failing case needs an issue classification.")
        if case["status"] == "fail":
            for issue_id in case["issue_ids"]:
                issue_cases.setdefault(issue_id, []).append(case["id"])
    for source in dataset["sources"]:
        parsed = urlsplit(source["url"])
        if parsed.scheme != "https" or parsed.query or parsed.fragment or parsed.username:
            raise ValueError("Publish only canonical HTTPS source links without account/query data.")
    unknown = dataset["observations"]["unmeasured"]
    if any(value is not None for value in unknown.values()):
        raise ValueError("Unmeasured quality must remain null.")
    return {
        "subject": dataset["subject"],
        "assessed_cases": len(cases),
        "status_counts": dict(Counter(case["status"] for case in cases)),
        "distinct_failing_issue_clusters": issue_cases,
        "account_count": dataset["account_count"],
        "interpretation": "Overlapping case-level observations from one account; status counts are not independent accuracy samples or an exhaustive product guarantee.",
        "observed_controls": dataset["observations"],
        "unmeasured_quality": unknown,
    }


def scope_regression(fixture: dict) -> dict:
    sys.path.insert(0, str(ROOT / "services/api"))
    from app.research_metrics import audit_structured_claims

    return {
        "subject": fixture["subject"],
        "same_numeric_value": fixture["original"][0]["value"] == fixture["broadened"][0]["value"],
        "faithful": audit_structured_claims(fixture["original"], fixture["faithful"]),
        "broadened": audit_structured_claims(fixture["original"], fixture["broadened"]),
        "limit": fixture["method"],
    }


def report() -> dict:
    result = audit(json.loads(DATASET.read_text(encoding="utf-8")))
    result["dataset_sha256_lf"] = text_digest(DATASET.read_bytes())
    result["synthetic_scope_regression"] = scope_regression(json.loads(SCOPE_FIXTURE.read_text(encoding="utf-8")))
    result["synthetic_scope_fixture_sha256_lf"] = text_digest(SCOPE_FIXTURE.read_bytes())
    return result


def verify_images() -> int:
    folder = ROOT / "docs/evidence/elip-deep-memory-2026-11-29"
    manifest = json.loads((folder / "screenshot-manifest.json").read_text(encoding="utf-8"))
    for item in manifest:
        name = item["file"]
        if Path(name).name != name:
            raise ValueError("Evidence paths must be local filenames.")
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != item["published_sha256"]:
            raise ValueError("Published screenshot digest mismatch.")
    return len(manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = report()
    if args.check:
        if result != json.loads(OUTPUT.read_text(encoding="utf-8")):
            raise SystemExit("Deep audit replay is stale; regenerate and review.")
        images = verify_images()
        print(f"Verified 54 assessed cases, {images} image hashes and the synthetic scope regression; no vendor requests.")
    else:
        OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"assessed_cases": result["assessed_cases"], "status_counts": result["status_counts"], "output": str(OUTPUT)}, indent=2))


if __name__ == "__main__":
    main()
