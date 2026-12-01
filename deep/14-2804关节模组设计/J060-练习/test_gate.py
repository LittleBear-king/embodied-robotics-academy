import copy
from unittest import TestCase
from gate import cases, check


class GateTest(TestCase):
    def setUp(self):
        self.data = cases()["nominal"]
        self.records = self.data["records"]

    def test_known_partial_input_has_exact_three_blockers(self):
        r = cases()["partial"]
        self.assertEqual(check(r["candidate"], r["records"])["findings"],
                         [("layout_summary", "wrong_revision"), ("thermal_note", "missing"),
                          ("protection_observation", "independence_unverified")])

    def test_full_alignment_is_discussion_not_manufacturing(self):
        r = check("P2", self.records)
        self.assertEqual(r["findings"], [])
        self.assertEqual(r["paper_review"], "paper_ready_for_discussion")
        self.assertEqual(r["real_manufacturing_release"], "not_evaluated")

    def test_substituted_rule_report_cannot_satisfy_hardware_proof(self):
        self.records["protection_observation"] = copy.deepcopy(self.records["rule_summary"])
        self.assertEqual(check("P2", self.records)["findings"],
                         [("protection_observation", "out_of_scope")])

    def test_same_revision_negative_evidence_not_missing(self):
        self.records["thermal_note"]["state"] = "contradicted"
        self.assertEqual(check("P2", self.records)["findings"], [("thermal_note", "does_not_support")])

    def test_select_another_revision_no_silent_fallback(self):
        r = check("P3", self.records)
        self.assertEqual(len(r["findings"]), 5)
        self.assertEqual({reason for _, reason in r["findings"]}, {"wrong_revision"})

    def test_empty_candidate_refused(self):
        with self.assertRaises(ValueError):
            check("", self.records)
