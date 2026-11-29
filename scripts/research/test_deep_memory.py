import copy
import json
import unittest

from audit_deep_memory import (
    DATASET,
    SCOPE_FIXTURE,
    audit,
    scope_regression,
    text_digest,
)


class DeepMemoryAuditTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(DATASET.read_text(encoding="utf-8"))

    def test_status_counts_preserve_uncertainty_and_overlapping_issues(self):
        result = audit(self.data)
        self.assertEqual(result["assessed_cases"], 54)
        self.assertEqual(result["status_counts"], {"pass": 39, "fail": 4, "inconclusive": 10, "unsupported": 1})
        self.assertEqual(len(result["distinct_failing_issue_clusters"]), 3)
        self.assertEqual(result["distinct_failing_issue_clusters"]["LOC-02"], ["M04", "F06"])
        self.assertTrue(all(value is None for value in result["unmeasured_quality"].values()))

    def test_pass_without_evidence_and_unknown_references_are_rejected(self):
        self.data["cases"][0]["evidence_ids"] = []
        with self.assertRaisesRegex(ValueError, "needs evidence"):
            audit(self.data)
        self.data["cases"][0]["evidence_ids"] = ["invented-evidence"]
        with self.assertRaisesRegex(ValueError, "unknown evidence"):
            audit(self.data)

    def test_unexecuted_metrics_cannot_be_filled_with_perfect_scores(self):
        self.data["observations"]["unmeasured"]["precision_at_5"] = 1.0
        with self.assertRaisesRegex(ValueError, "remain null"):
            audit(self.data)

    def test_raw_fields_and_duplicate_ids_are_rejected(self):
        changed = copy.deepcopy(self.data)
        changed["cases"][0]["raw_transcript"] = "must never enter the public projection"
        with self.assertRaisesRegex(ValueError, "unapproved fields"):
            audit(changed)
        self.data["cases"][1]["id"] = self.data["cases"][0]["id"]
        with self.assertRaisesRegex(ValueError, "54 unique"):
            audit(self.data)

    def test_same_numbers_do_not_validate_changed_metric_scope(self):
        fixture = json.loads(SCOPE_FIXTURE.read_text(encoding="utf-8"))
        result = scope_regression(fixture)
        self.assertTrue(result["same_numeric_value"])
        self.assertTrue(result["faithful"]["passed"])
        self.assertFalse(result["broadened"]["passed"])
        self.assertEqual({change["field"] for change in result["broadened"]["factual_changes"]}, {"metric", "qualifier"})

    def test_fixture_hash_is_checkout_independent(self):
        lf = DATASET.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(text_digest(lf), text_digest(lf.replace(b"\n", b"\r\n")))
        self.assertNotEqual(text_digest(lf), text_digest(lf + b" "))


if __name__ == "__main__":
    unittest.main()
