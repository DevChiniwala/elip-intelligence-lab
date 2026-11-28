"""The audit must not convert a narrow UI pass into unmeasured product quality."""

import copy
import json
import unittest

from audit_account_observations import DATASET, audit, observation_digest


class ObservationAuditTests(unittest.TestCase):
    def setUp(self):
        self.dataset = json.loads(DATASET.read_text(encoding="utf-8"))

    def test_recorded_limit_mismatch_and_narrow_remote_pass(self):
        result = audit(self.dataset)["cohorts"][0]
        self.assertEqual(result["card_limit_excess"], 4)
        self.assertTrue(result["card_limit_mismatch_observed"])
        self.assertEqual(result["rendered_work_mode_assessable"], 9)
        self.assertEqual(result["rendered_work_mode_violations"], 0)
        self.assertEqual(result["source_work_mode_assessable"], 1)
        for field in ["precision_at_5", "all_profile_hard_constraint_violation_rate", "duplicate_recommendation_rate", "response_latency_ms", "explanation_faithfulness_rate"]:
            self.assertIsNone(result[field])

    def test_missing_or_conflicting_mode_is_not_a_pass(self):
        changed = copy.deepcopy(self.dataset)
        cards = changed["search_cohorts"][0]["cards"]
        cards[0]["rendered_work_mode"] = None
        cards[1]["rendered_work_mode"] = "on_site"
        result = audit(changed)["cohorts"][0]
        self.assertEqual(result["rendered_work_mode_unknown"], 1)
        self.assertEqual(result["rendered_work_mode_violations"], 1)
        self.assertEqual(result["rendered_work_mode_violation_rate"], 0.125)

    def test_follow_up_cap_pass_does_not_erase_original_incident(self):
        results = audit(self.dataset)["cohorts"]
        self.assertEqual(len(results), 2)
        self.assertTrue(results[0]["card_limit_mismatch_observed"])
        self.assertFalse(results[1]["card_limit_mismatch_observed"])
        self.assertEqual(results[1]["rendered_card_count"], 1)
        self.assertEqual(results[1]["card_limit_excess"], 0)
        self.assertEqual(results[1]["source_work_mode_assessable"], 0)
        self.assertIsNone(results[1]["explanation_faithfulness_rate"])

    def test_inconsistent_capture_is_rejected(self):
        self.dataset["search_cohorts"][0]["rendered_card_count"] = 8
        with self.assertRaisesRegex(ValueError, "agree"):
            audit(self.dataset)

    def test_invalid_maximum_is_rejected(self):
        for maximum in [0, -1, True, "5"]:
            changed = copy.deepcopy(self.dataset)
            changed["search_cohorts"][0]["requested_max"] = maximum
            with self.assertRaisesRegex(ValueError, "positive integer"):
                audit(changed)

    def test_checkout_line_endings_do_not_invalidate_evidence_digest(self):
        lf = DATASET.read_bytes().replace(b"\r\n", b"\n")
        crlf = lf.replace(b"\n", b"\r\n")
        self.assertEqual(observation_digest(lf), observation_digest(crlf))
        self.assertNotEqual(observation_digest(lf), observation_digest(lf + b" "))


if __name__ == "__main__":
    unittest.main()
