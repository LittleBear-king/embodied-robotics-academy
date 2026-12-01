import unittest
import json
from math import sqrt
from fixtures import DOC
from pilot_review import review


class PilotTest(unittest.TestCase):
    def data(self):
        return json.loads(DOC)

    def test_centered_and_shifted_have_same_spread_not_same_margin(self):
        d=review(self.data())["batches"]
        b,x=d["centered"],d["shifted"]
        self.assertAlmostEqual(b["sample_sd"],sqrt(.025),12)
        self.assertAlmostEqual(b["descriptive_cp"],x["descriptive_cp"],12)
        self.assertAlmostEqual(b["descriptive_cpk"],.5/(3*sqrt(.025)),12)
        self.assertAlmostEqual(x["descriptive_cpk"],.3/(3*sqrt(.025)),12)

    def test_first_piece_not_in_batch_and_release_false(self):
        y=review(self.data())
        self.assertTrue(y["first_piece_paper_reference"])
        self.assertEqual(y["batches"]["centered"]["observed"],5)
        self.assertFalse(y["real_production"])
        self.assertFalse(y["real_process_capability_established"])

    def test_missing_and_unstable_data_do_not_get_indices(self):
        p=review(self.data())["batches"]
        self.assertEqual((p["incomplete"]["entered"],p["incomplete"]["observed"],p["incomplete"]["unobserved"]),(7,5,2))
        self.assertEqual(p["incomplete"]["state"],"incomplete_input")
        self.assertIsNone(p["incomplete"]["descriptive_cpk"])
        self.assertEqual(p["not_stable"]["state"],"insufficient_process_evidence")
        self.assertEqual(p["constant"]["state"],"no_resolved_spread")

    def test_ordinary_observed_counts_are_not_indices(self):
        p=review(self.data())["batches"]["outside"]
        self.assertEqual(p["paper_out_of_bounds"],1)
        self.assertEqual(p["observed_fraction"],.8)
        self.assertIsNotNone(p["descriptive_cpk"])

    def test_duplicate_and_wrong_revision(self):
        d=self.data()
        d["batches"][0]["measurements"][0]["id"]=d["first_piece"]["id"]
        with self.assertRaises(ValueError):
            review(d)
        d=self.data()
        d["batches"][0]["revision"]="paper-R1"
        wrong=review(d)["batches"]["centered"]
        self.assertEqual(wrong["state"],"incomparable_scope")
        self.assertIsNone(wrong["paper_in_bounds"])

    def test_refuse_production_scope_and_wrong_denominator(self):
        d=self.data()
        d["scope"]="production"
        with self.assertRaises(ValueError):
            review(d)
        d=self.data()
        d["batches"][0]["entered"]=4
        with self.assertRaises(ValueError):
            review(d)
