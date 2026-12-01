import copy
import json
import unittest
from accept_capstone import ROOT, assess
class CapstoneTest(unittest.TestCase):
    samples = json.loads((ROOT / "packets.json").read_text(encoding="utf-8"))

    def test_nominal_offline(self):
        result = assess(self.samples["nominal"])
        self.assertTrue(result["offline_acceptance_candidate"])
        self.assertEqual(result["open_risks"], ["not_real_hardware"])
        self.assertFalse(result["real_operation_approved"])
        self.assertFalse(result["rollback_executed_by_checker"])

    def test_escaped_negative_is_hard_stop(self):
        self.assertIn("mismatch:R2", assess(self.samples["escaped_negative"])["blockers"])

    def test_bad_binding_and_missing(self):
        self.assertEqual(assess(self.samples["wrong_evidence"])["blockers"], ["revision_mismatch:R1", "missing:R3"])

    def test_open_risks_can_block(self):
        row = copy.deepcopy(self.samples["nominal"])
        row["open_risks"][0]["blocks_offline"] = True
        self.assertEqual(assess(row)["blockers"], ["risk_blocks_offline:not_real_hardware"])

    def test_risk_needs_owner(self):
        row = copy.deepcopy(self.samples["nominal"])
        row["open_risks"][0]["owner_role"] = ""
        self.assertEqual(assess(row)["blockers"], ["risk_incomplete"])

    def test_actual_scope_refused(self):
        row = dict(self.samples["nominal"], scope="real_operation")
        self.assertFalse(assess(row)["offline_acceptance_candidate"])
        self.assertIn("scope", assess(row)["blockers"])
