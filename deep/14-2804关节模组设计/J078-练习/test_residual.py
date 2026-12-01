import unittest
from fixtures import HOLDOUT
from residual import estimate, rows, audit


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.r = dict(rows(HOLDOUT))
        self.p = estimate([.07,.09],[.19,.21],[-.05,-.03],.04)

    def test_anchor_estimates_and_symmetry(self):
        for a,b in zip(self.p,(.08,.12,.04)):
            self.assertAlmostEqual(a,b,12)
        with self.assertRaises(ValueError):
            estimate([.07,.09],[-.05,-.03],[.19,.21],.04)

    def test_hand_budget_nonzero_slope(self):
        observed,terms,rest,bound,verdict = audit(self.r["positive_rising"],self.p)
        self.assertAlmostEqual(observed,.17,12)
        self.assertAlmostEqual(terms["delay"][0],-.04,12)
        self.assertAlmostEqual(rest,.01,12)
        self.assertAlmostEqual(bound,.065,12)
        self.assertEqual(verdict,"inside_paper_budget")

    def test_compare_a_known_and_missing_inertia(self):
        known = audit(self.r["accelerating_covered"],self.p)
        missing = audit(self.r["accelerating_missing"],self.p)
        self.assertAlmostEqual(known[1]["inertia"][0],.05,12)
        self.assertAlmostEqual(known[2],0,12)
        self.assertAlmostEqual(missing[2],.05,12)
        self.assertLess(abs(missing[2]),missing[3])  # numeric fit still insufficient
        self.assertEqual(missing[4],"missing_inertia_evidence")

    def test_bounded_fail_and_missing_acceleration(self):
        self.assertEqual(audit(self.r["under_zero_slope"],self.p)[4],"outside_paper_budget")
        self.assertEqual(audit(self.r["zero_row_missing_timestamp"],self.p)[4],
                         "missing_inertia_evidence")

    def test_rising_and_falling_switch_only_delay(self):
        r = self.r["positive_rising"]
        x = audit(r,self.p)[1]
        y = audit(dict(r,slope=-r["slope"]),self.p)[1]
        for k in x:
            if k == "delay":
                self.assertEqual(x[k][0],-y[k][0])
            else:
                self.assertEqual(x[k],y[k])

    def test_missing_and_nonfinite_rows(self):
        with self.assertRaises(ValueError):
            list(rows(HOLDOUT.replace("static,.28","static,")))
        with self.assertRaises(ValueError):
            list(rows(HOLDOUT.replace("static,.28","static,nan")))
