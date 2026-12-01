import json
import unittest
from fixtures import LOTS
from incoming_review import assess, sample


class IncomingTest(unittest.TestCase):
    def data(self):
        return json.loads(LOTS)

    def test_good_observed_is_not_whole_lot(self):
        p=assess(self.data()["nominal"])
        self.assertEqual(p["paper_status"],"paper_observed_subset_matches")
        self.assertEqual((p["declared"],p["observed"],p["not_observed"]),(8,3,5))
        self.assertFalse(p["physical_lot_release"])

    def test_document_and_revision_are_independent(self):
        x=self.data()
        self.assertEqual(assess(x["no_certificate"])["paper_status"],"paper_missing_supplier_scope")
        self.assertEqual(assess(x["wrong_revision"])["paper_status"],"paper_revision_or_datum_mismatch")

    def test_boundary_unknown_and_confirmed_outside(self):
        x=self.data()
        self.assertEqual(assess(x["crosses_limit"])["paper_status"],"paper_sample_unresolved")
        self.assertEqual(assess(x["confirmed_outside"])["paper_status"],"paper_sample_nonconforming")
        self.assertEqual(sample({"value":"10.08","half":"0.02"})["state"],"in_paper_bounds")

    def test_cannot_substitute_even_with_observed_good_samples(self):
        x=assess(self.data()["attempt_substitution"])
        self.assertEqual(x["paper_status"],"paper_substitution_blocked")
        self.assertFalse(x["physical_substitution"])

    def test_small_subset_missing_identity_and_nonfinite(self):
        x=self.data()["nominal"]
        x["measurements"].pop()
        self.assertEqual(assess(x)["paper_status"],"paper_insufficient_observations")
        x["measurements"].append(x["measurements"][0])
        with self.assertRaises(ValueError):
            assess(x)
        with self.assertRaises(ValueError):
            sample({"value":"NaN","half":"0.02"})

    def test_wrong_datum_applies_even_with_revision_same(self):
        x=self.data()["nominal"]
        x["datum"]="paper-datum-B"
        self.assertEqual(assess(x)["paper_status"],"paper_revision_or_datum_mismatch")
