from math import acos, pi, sqrt
from cmath import exp
from unittest import TestCase
from pi_paper import characteristic, response, step


class TestPaperLoop(TestCase):
    def test_quiet_geometric_response(self):
        self.assertEqual(step(1, 0.5, 4), [0, 0.5, 0.75, 0.875, 0.9375])

    def test_first_actuation_indices_and_feedback_delay(self):
        self.assertEqual(step(1, 0.5, 3, True), [0, 0, 0.5, 1])

    def test_independent_pole_factor_at_margin(self):
        for z in (0.5, exp(1j*pi/3), exp(-1j*pi/3)):
            self.assertAlmostEqual(abs(characteristic(z, 2, 1, True)), 0)
        self.assertEqual(step(2,1,9,True), [0,0,1,2,2,1,0,0,1,2])
        with self.assertRaises(ValueError):
            response(pi/3, 2, 1, True)

    def test_growth_vs_no_delay_independent_factor(self):
        z = (1+2j)/2
        self.assertGreater(abs(z), 1)
        self.assertAlmostEqual(abs(characteristic(z,2.5,1.25,True)), 0)
        self.assertAlmostEqual(step(2.5,1.25,60)[-1], 1, places=12)
        self.assertGreater(max(abs(y) for y in step(2.5,1.25,60,True)), 100)

    def test_half_power_via_scalar_direct_response(self):
        omega = acos(3/4)
        analytic = 0.5 / (exp(1j*omega)-0.5)
        self.assertAlmostEqual(abs(analytic), 1/sqrt(2))
        self.assertAlmostEqual(abs(response(omega, 1, 0.5)-analytic), 0)

    def test_invalid_grid_rejected(self):
        with self.assertRaises(ValueError):
            step(1,0.5,0)
