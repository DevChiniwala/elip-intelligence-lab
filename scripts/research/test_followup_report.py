import copy
import json
import unittest

from audit_followup_report import REPORT, audit


class FollowUpReportTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_report_retains_unknowns(self):
        result = audit(self.report)
        self.assertFalse(result["independently_verified"])
        self.assertIsNone(result["product_failure_rate"])
        self.assertEqual(result["prior_audit_case_count_delta"], 0)

    def test_rejects_invented_firsthand_evidence(self):
        for field, value in [
            ("evidence_class", "observed"),
            ("independently_verified", True),
            ("evidence_refs", ["invented-screenshot"]),
            ("audit_case_count_delta", 3),
        ]:
            report = copy.deepcopy(self.report)
            report[field] = value
            with self.assertRaises(ValueError):
                audit(report)

    def test_rejects_guessed_error_root_cause_or_rates(self):
        for field, value in [
            ("observed_at", "2026-11-29"),
            ("verbatim_error", "Invented exact message"),
            ("verified_backend_root_cause", "unique constraint"),
            ("product_failure_rate", 1),
        ]:
            report = copy.deepcopy(self.report)
            report[field] = value
            with self.assertRaises(ValueError):
                audit(report)

    def test_rejects_raw_authenticated_material(self):
        report = {**self.report, "raw_network_capture": "not permitted"}
        with self.assertRaises(ValueError):
            audit(report)
