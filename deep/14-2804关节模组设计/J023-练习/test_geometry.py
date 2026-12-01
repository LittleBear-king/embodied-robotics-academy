from fractions import Fraction as F
import unittest
from geometry import Layout


class LayoutTests(unittest.TestCase):
    def test_nominal_center_conflict_with_same_sun_and_ring(self):
        bad = Layout(20, 19, 60, 4)
        self.assertEqual(bad.centers, (F(39, 2), F(41, 2)))
        self.assertEqual(bad.flags(), (False, True, True))

    def test_center_and_clearance_do_not_imply_phase(self):
        self.assertEqual(Layout(20, 20, 60, 3).flags(), (True, False, True))

    def test_center_and_phase_do_not_imply_clearance(self):
        self.assertEqual(Layout(20, 20, 60, 8).flags(), (True, True, False))

    def test_five_slots_pass_synthetic_prefilter(self):
        working = Layout(20, 20, 60, 5)
        self.assertEqual(working.flags(), (True, True, True))
        self.assertAlmostEqual(working.slack, 1.5114100917)

    def test_touching_with_no_gap_does_not_pass(self):
        touching = Layout(26, 22, 70, 6)
        self.assertEqual(touching.flags(), (True, True, False))

    def test_planet_index_may_differ_from_rigid_pattern(self):
        case = Layout(16, 17, 50, 3)
        self.assertEqual(case.flags(), (True, True, True))
        self.assertEqual(case.planet_units(1), 11)
        self.assertEqual(case.extra_units(1), F(1, 3))

    def test_module_scales_lengths_but_not_phase(self):
        a, b = Layout(20, 20, 60, 4), Layout(20, 20, 60, 4, F(1, 2))
        self.assertEqual(b.centers, (10, 10))
        self.assertEqual(a.phase_steps, b.phase_steps)
        self.assertAlmostEqual(b.slack * 2, a.slack)


if __name__ == "__main__":
    unittest.main()
