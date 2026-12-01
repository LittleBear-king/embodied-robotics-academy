import unittest
import json
from decimal import Decimal as D
from fixtures import JSON
from budget_review import bundle


class BudgetReviewTest(unittest.TestCase):
    def prep(self):
        return json.loads(JSON)

    def test_independent_delta_and_shared_offset(self):
        a=bundle(self.prep())["pairs"]["matched"]
        self.assertEqual(tuple(map(D,[a["delta"],a["low"],a["high"]])),(D(".2"),D(".13"),D(".27")))
        self.assertTrue(a["shared_cancelled"])

    def test_not_all_calibration_uncertainty_cancels(self):
        r=bundle(self.prep())["pairs"]
        a=r["different_calibration"]
        self.assertEqual((D(a["low"]),D(a["high"])),(D("-.17"),D(".57")))
        self.assertEqual(a["state"],"direction_unresolved")
        self.assertEqual(r["negative"]["state"],"negative_bound")
        bad=self.prep()
        bad["pairs"][0]["new_cal_half"]=".12"
        with self.assertRaisesRegex(ValueError,"inconsistent"):
            bundle(bad)

    def test_explicit_missing_and_zero_denominator(self):
        x=bundle(self.prep())
        self.assertEqual(x["pairs"]["missing_error_bound"]["state"],"unknown_bounds_or_identity")
        self.assertEqual(x["counts"]["missing_denominator"]["state"],"unknown_denominator")
        self.assertEqual(x["counts"]["no_exposure"]["state"],"no_exposure")

    def test_censoring_is_not_population_estimate(self):
        r=bundle(self.prep())
        counts=r["counts"]
        self.assertEqual(counts["baseline_scope"]["sample_bounds"],["1/5","1/5"])
        self.assertEqual(counts["candidate_scope"]["sample_bounds"],["9/100","9/100"])
        self.assertEqual(counts["censored_scope"]["sample_bounds"],["1/5","2/5"])
        self.assertFalse(r["population_rate_estimated"])
        self.assertFalse(r["hardware_qualified"])

    def test_zero_inside_bound_is_unresolved(self):
        d=self.prep()
        d["pairs"][0]["candidate"]="10.07"
        self.assertEqual(bundle(d)["pairs"]["matched"]["state"],"direction_unresolved")

    def test_bad_count_and_duplicate(self):
        for value in (True,3,-1):
            d=self.prep()
            d["counts"][0]["entered"]=value
            with self.assertRaises(ValueError):
                bundle(d)
        d=self.prep()
        d["pairs"].append(d["pairs"][0])
        with self.assertRaises(ValueError):
            bundle(d)
