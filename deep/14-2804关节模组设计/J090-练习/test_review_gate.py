import unittest
import json
from fixtures import PACKETS
from review_gate import assess


class ReviewGateTest(unittest.TestCase):
    def data(self):
        return json.loads(PACKETS)

    def test_complete_hypothesis_is_not_real_release(self):
        p=assess(self.data()["known_scope"])
        self.assertEqual(p["status"],"paper_set_reproducible_under_declared_scope")
        self.assertEqual(p["real_release"],"denied")
        self.assertEqual(p["unresolved"],[])
        self.assertEqual(p["retained_blockers"],["no_hardware_test","no_release_authority"])

    def test_failures_and_missing_separate(self):
        d=self.data()
        a,b=assess(d["missing_thermal"]),assess(d["budget_failure"])
        self.assertEqual(a["ledger"]["thermal_window"],"missing")
        self.assertEqual(b["ledger"]["measurement_budget"],"failed")
        self.assertEqual(a["status"],b["status"])
        self.assertEqual(a["real_release"],b["real_release"])

    def test_same_title_from_wrong_scope(self):
        x=assess(self.data()["stale_revision"])
        self.assertEqual(x["ledger"]["direction_and_power"],"scope_mismatch")
        self.assertEqual(x["unresolved"],["direction_and_power"])

    def test_deny_wrong_use_even_with_paper_completeness(self):
        x=assess(self.data()["wrong_requested_use"])
        self.assertEqual(x["status"],"requested_use_denied")
        self.assertEqual(x["unresolved"],[])

    def test_omitted_required_or_missing_provenance(self):
        p=self.data()["known_scope"]
        del p["evidence"]["geometry_refusal"]
        p["evidence"]["thermal_window"]["record"]=""
        x=assess(p)
        self.assertEqual(x["ledger"]["geometry_refusal"],"missing")
        self.assertEqual(x["ledger"]["thermal_window"],"missing_provenance")

    def test_no_bypass_by_erasing_a_blocker_or_declaring_approved(self):
        p=self.data()["known_scope"]
        p["known_blocks"].pop()
        with self.assertRaises(ValueError):
            assess(p)
        p=self.data()["known_scope"]
        p["evidence"]["geometry_refusal"]["state"]="approved"
        with self.assertRaises(ValueError):
            assess(p)
