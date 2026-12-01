import json
import unittest
from review_bundle import ROOT, review

class ReviewTest(unittest.TestCase):
    samples = json.loads((ROOT / "samples.json").read_text(encoding="utf-8"))

    def run_sample(self, name):
        return review(self.samples[name], iter([9, 12, 15, 22, 30, 33]).__next__)

    def test_duration(self):
        self.assertEqual([row["elapsed_ns"] for row in self.run_sample("P2")["steps"]], [3, 7, 3])

    def test_eligible(self):
        result = self.run_sample("P2")
        self.assertTrue(result["eligible_offline"])
        self.assertFalse(result["real_publication"])

    def test_missing_document(self):
        result = self.run_sample("Q5")
        self.assertFalse(result["eligible_offline"])
        self.assertEqual((result["steps"][2]["state"], result["steps"][2]["detail"]), ("missing", "manifest_absent"))

    def test_changed_replay(self):
        self.assertEqual(self.run_sample("C8")["steps"][1]["detail"], "unexpected_trace")

    def test_independent_blockers(self):
        self.assertEqual([row["detail"] for row in self.run_sample("N6")["steps"]], ["scope_not_offline", "trace_absent", "manifest_mismatch"])

    def test_nonmonotonic_rejected(self):
        with self.assertRaises(ValueError):
            review(self.samples["P2"], iter([9, 8]).__next__)
