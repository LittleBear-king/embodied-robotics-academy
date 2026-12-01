from fractions import Fraction as Q
import unittest
from preload import exact_gap, envelope, opposed_response, symmetric_point


class PreloadChecks(unittest.TestCase):
    def test_true_corners_and_fictitious_combination(self):
        self.assertEqual(envelope("cold"),(Q("-4.5"),9))
        self.assertEqual(envelope("hot"),(-10,Q("5.5")))
        self.assertEqual(envelope("hot",True),(Q("-12.5"),8))
        self.assertEqual(exact_gap(15,10,7,1,-2),-10)

    def test_equal_and_opposite_have_nonzero_internal_load(self):
        point=symmetric_point(-10)
        self.assertEqual(point["compression_each_um"],5)
        self.assertAlmostEqual(point["internal_each_n"],8.94427191)
        self.assertEqual(opposed_response(-10,0),0)

    def test_tangent_matches_finite_difference_on_both_sides(self):
        for gap in (-10,-4.5,-.4):
            h=1e-6
            reference=symmetric_point(gap)["small_signal_n_per_um"]
            slope=(opposed_response(gap,h)-opposed_response(gap,-h))/(2*h)
            self.assertAlmostEqual(slope,reference,places=7)

    def test_lift_off_and_open_neighbor(self):
        self.assertEqual(opposed_response(4,1),0)
        self.assertAlmostEqual(opposed_response(4,3),.8)
        self.assertAlmostEqual(opposed_response(-10,6),.8*11**1.5)
        self.assertEqual(symmetric_point(0)["small_signal_n_per_um"],0)

    def test_force_is_not_linear_in_geometric_closure(self):
        f=lambda gap:symmetric_point(gap)["internal_each_n"]
        self.assertAlmostEqual(f(-8)/f(-2),8.)
        s=lambda gap:symmetric_point(gap)["small_signal_n_per_um"]
        self.assertAlmostEqual(s(-8)/s(-2),2.)

    def test_bad_reference_inputs(self):
        with self.assertRaises(ValueError):
            exact_gap(15,9,6,2,0)
        with self.assertRaises(ValueError):
            symmetric_point(-1,-.8)
