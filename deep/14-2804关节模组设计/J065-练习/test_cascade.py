from fractions import Fraction as F
from unittest import TestCase
from cascade import Point, outer_characteristic, trace


class CascadeTest(TestCase):
    def test_independent_early_step_table(self):
        rows = trace([F(1)]*3, inner_retention=F(1,2), outer_gain=F(1,4), reference_step=F(1,4))
        self.assertEqual(rows[:2], [Point(F(1), F(1,4), F(0), F(1,32)),
                                    Point(F(1), F(1,2), F(1,32), F(5,64))])

    def test_independent_error_accounting(self):
        for point in trace([F(1)]*8, inner_retention=F(1,2), outer_gain=F(1,4), reference_step=F(1,4)):
            self.assertEqual(point.target-point.position, point.lag+point.track)

    def test_limiting_reference_does_not_change_declared_homogeneous_poles(self):
        z = 0.75 + 0.25j
        self.assertAlmostEqual(abs(outer_characteristic(z,F(1,2),F(1,4))), 0)
        free = trace([F(1)]*2, inner_retention=F(1,2), outer_gain=F(1,4))
        limited = trace([F(1)]*2, inner_retention=F(1,2), outer_gain=F(1,4), reference_step=F(1,4))
        self.assertNotEqual(free[-1].position, limited[-1].position)

    def test_outer_gain_can_destabilize_despite_inner_retention(self):
        z = 0.75 + (11**0.5)/4*1j
        self.assertAlmostEqual(abs(outer_characteristic(z,F(1,2),F(3,2))), 0)
        self.assertGreater(abs(z), 1)
        bad = trace([F(1)]*60, inner_retention=F(1,2), outer_gain=F(3,2), reference_step=F(1,4))
        self.assertGreater(max(abs(p.position) for p in bad), 50)

    def test_rate_limits_both_directions_without_controlling_velocity(self):
        rows = trace([F(1),F(-1),F(-1)], inner_retention=F(1,2), outer_gain=F(1,4), reference_step=F(1,4))
        self.assertEqual([p.reference for p in rows], [F(1,4),F(0),F(-1,4)])
        self.assertGreater(rows[1].position, rows[0].position)

    def test_bad_model_parameters_refused(self):
        with self.assertRaises(ValueError):
            trace([F(1)],inner_retention=F(1),outer_gain=F(1,4))
        with self.assertRaises(ValueError):
            trace([F(1)],inner_retention=F(1,2),outer_gain=F(1,4),reference_step=F(0))
