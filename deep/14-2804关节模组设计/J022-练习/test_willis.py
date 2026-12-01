from fractions import Fraction as F
import unittest

from willis import Stage, estimate_ratio, fixture


class Tests(unittest.TestCase):
    def test_fixed_ring_exact_and_negative(self):
        stage = Stage(20, 60)
        self.assertEqual(stage.ratio, 4)
        self.assertEqual(stage.carrier(120, 0), 30)
        self.assertEqual(stage.carrier(-120, 0), -30)
        self.assertEqual(stage.carrier(0, 0), 0)

    def test_carrier_fixed_ring_opposite(self):
        s = Stage(20, 60)
        self.assertEqual(s.residual(120, -40, 0), 0)
        self.assertNotEqual(s.residual(120, 40, 0), 0)

    def test_shift_all_rates_keeps_constraint(self):
        s = Stage(20, 60)
        self.assertEqual(s.carrier(120, 8), 36)
        self.assertEqual(s.carrier(129, 17), 45)
        self.assertEqual(s.residual(7, 7, 7), 0)

    def test_fixing_ring_when_actually_moving_corrupts_fit(self):
        self.assertEqual(estimate_ratio(fixture), 4)
        ignored = [(s, 0, c) for s, _, c in fixture]
        self.assertEqual(estimate_ratio(ignored), F(10, 3))

    def test_sign_mismatch_detected(self):
        s = Stage(20, 60)
        self.assertEqual([s.residual(*r) for r in fixture], [0]*len(fixture))
        a, b, c = fixture[0]
        self.assertNotEqual(s.residual(a, b, -c), 0)

    def test_no_relative_motion_cannot_identify_ratio(self):
        with self.assertRaisesRegex(ValueError, "identifiable"):
            estimate_ratio([(7, 7, 7), (0, 0, 0)])
        with self.assertRaises(ValueError):
            Stage(60, 20)


if __name__ == "__main__":
    unittest.main()
