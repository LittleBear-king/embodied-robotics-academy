import unittest
from statistics import stdev, mean
from stack import STATES, span, exhaust, moments, draw_pairs, status, local_angle_rad


class StackTest(unittest.TestCase):
    def test_exact_signed_endpoints(self):
        for state, expected in {"cold":(40,156), "hot":(-1,123)}.items():
            self.assertEqual(span(STATES[state]), expected)
            self.assertEqual(exhaust(STATES[state]), expected)

    def test_variance_sign_and_dependence(self):
        rows = STATES["hot"]
        self.assertAlmostEqual(moments(rows)[1]**2, 276)
        self.assertGreater(moments(rows,-1)[1], moments(rows)[1])
        self.assertLess(moments(rows,1)[1], moments(rows)[1])

    def test_synthetic_population_reproduces_model(self):
        for scenario, rho in (("independent",0),("positive",1),("negative",-1)):
            data = draw_pairs(12_000, dependence=scenario)
            for state, vals in data.items():
                mu, sigma = moments(STATES[state],rho)
                self.assertAlmostEqual(mean(vals), mu, delta=.8)
                self.assertAlmostEqual(stdev(vals), sigma, delta=.8)
                lo, hi = span(STATES[state])
                self.assertTrue(all(lo <= v <= hi for v in vals))

    def test_thermal_pairing_preserves_common_geometry(self):
        data = draw_pairs(500)
        for c,h in zip(data["cold"],data["hot"]):
            self.assertTrue(25 <= c-h <= 49)

    def test_closed_window_and_no_fake_friction(self):
        self.assertEqual(status(0),"nonpositive_geometry")
        self.assertEqual(status(24),"small_clearance_proxy")
        self.assertEqual(status(25),"inside_teaching_window")
        self.assertEqual(status(125),"inside_teaching_window")
        self.assertEqual(status(126),"large_play_proxy")

    def test_local_angle_units_and_invalid_input(self):
        self.assertEqual(local_angle_rad(100,10),.01)
        with self.assertRaises(ValueError):
            local_angle_rad(-1,10)
        with self.assertRaises(ValueError):
            moments(STATES["cold"],2)
