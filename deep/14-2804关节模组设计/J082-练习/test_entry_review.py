import json
import unittest
from fixtures import CASES
from entry_review import assess, stored_energy_j


class EntryTest(unittest.TestCase):
    def setUp(self):
        self.p=json.loads(CASES)

    def test_paper_success_cannot_power(self):
        y=assess(self.p["paper_complete"])
        self.assertTrue(y["synthetic_sequence_complete"])
        self.assertFalse(y["real_power_approval"])
        self.assertTrue(all(not r["execute_hardware"] for r in y["record"]))

    def test_wrong_order_is_latched(self):
        y=assess(self.p["skipped_identity"])
        self.assertFalse(y["synthetic_sequence_complete"])
        self.assertEqual([x["reason"] for x in y["record"]],
                         ["stage_order_mismatch","paper_refusal_persists"])

    def test_missing_and_false_are_not_approval(self):
        rows=self.p["paper_complete"]
        for replacement in ({},{"revision_match":True,"approval_record_scope":False},
                            {"revision_match":1,"approval_record_scope":True}):
            rows[0]["evidence"]=replacement
            self.assertEqual(assess(rows)["record"][0]["reason"],"insufficient_evidence")

    def test_empty_or_partial_is_not_complete(self):
        self.assertFalse(assess([])["synthetic_sequence_complete"])
        self.assertFalse(assess(self.p["paper_complete"][:-1])["synthetic_sequence_complete"])

    def test_already_completed_is_not_additional_permission(self):
        rows=self.p["paper_complete"]
        rows.append(rows[-1])
        y=assess(rows)
        self.assertFalse(y["synthetic_sequence_complete"])
        self.assertEqual(y["record"][-1]["reason"],"paper_scope_exhausted")

    def test_independent_toy_energy_ledger(self):
        a,b=stored_energy_j(.02,4,3,2,.5)
        self.assertAlmostEqual(a,.16)
        self.assertAlmostEqual(b,6)
        c,d=stored_energy_j(.02,8,3,2,.5)
        self.assertAlmostEqual(c,.64)
        self.assertEqual(b,d)
        with self.assertRaises(ValueError):
            stored_energy_j(.02,4,3,float("nan"),.5)
