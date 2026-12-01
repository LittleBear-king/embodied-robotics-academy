import json
import unittest
from fixtures import RECORDS
from failure_review import diagnosis, evidence


class FailureReviewTest(unittest.TestCase):
    def setUp(self):
        self.d=json.loads(RECORDS)

    def test_same_symptom_different_reproducible_candidate(self):
        a,b=(self.d[k] for k in ("mapping_case","stale_feedback_case"))
        self.assertEqual(a["symptom"],b["symptom"])
        self.assertEqual(diagnosis(a)["candidates"],["signed_mapping_candidate"])
        self.assertEqual(diagnosis(b)["candidates"],["stale_feedback_candidate"])

    def test_overlap_and_missing_are_not_cause_certainty(self):
        self.assertEqual(diagnosis(self.d["overlap"])["state"],"multiple_candidates")
        self.assertEqual(diagnosis(self.d["missing_reference"])["state"],"insufficient_evidence")
        self.assertFalse(diagnosis(self.d["overlap"])["actual_cause_proved"])

    def test_independent_unchanged_control_required(self):
        a=self.d["replay_records"]["mapping"]
        r=evidence(a)
        self.assertTrue(r["paper_replay_reconciled"])
        self.assertFalse(r["actual_repair_done"])
        self.assertFalse(r["use_release"])
        a["untouched_control_pass"]=1
        self.assertFalse(evidence(a)["paper_replay_reconciled"])

    def test_false_fix_and_no_reproduced_failure(self):
        b=self.d["replay_records"]["stale"]
        b["after"]["feedback_age_ms"]=55
        self.assertFalse(evidence(b)["paper_replay_reconciled"])
        b["before"]=b["after"]
        self.assertFalse(evidence(b)["paper_replay_reconciled"])

    def test_reject_wrong_scope_and_bad_time(self):
        r=self.d["mapping_case"]
        with self.assertRaises(ValueError):
            diagnosis(dict(r,scope="production"))
        with self.assertRaises(ValueError):
            diagnosis(dict(r,feedback_age_ms=-1))

    def test_no_auto_cause_from_absence_of_signature(self):
        r=self.d["stale_feedback_case"]
        r["feedback_age_ms"]=3
        z=diagnosis(r)
        self.assertEqual(z["state"],"unresolved_without_supported_candidate")
        self.assertFalse(z["actual_cause_proved"])
