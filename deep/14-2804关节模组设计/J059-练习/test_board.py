from fractions import Fraction as F
from unittest import TestCase
from board import BOARD_ITEM, FIXTURE, LOOP, Box, clearances, loop_closed, review, thermal_rise


class ReviewTest(TestCase):
    def test_real_overlap_in_each_toy_axis_even_with_rule_pass_label(self):
        r = review(BOARD_ITEM, FIXTURE, LOOP, tuple(map(F, (2, 1, 3, 6))), "pass")
        self.assertEqual(r["separation_by_axis"], (-2, -3, -1))
        self.assertTrue(r["overlap_or_touch"])
        self.assertEqual(r["release"], "not_evaluated")

    def test_touch_and_positive_gap_are_not_equivalent(self):
        for z, expected in ((3, 0), (4, 1)):
            b = Box((2, 1, z), (5, 5, z+2))
            self.assertEqual(clearances(BOARD_ITEM, b)[2], expected)
            self.assertEqual(review(BOARD_ITEM, b, LOOP, None, "missing")["overlap_or_touch"], z == 3)

    def test_parallel_heat_flow_by_direct_balance(self):
        # 2 W cross shared 1 K/W, then split into 4/3 W and 2/3 W.
        self.assertEqual(F(4, 3)*3, F(2, 3)*6)
        self.assertEqual(F(4, 3)+F(2, 3), F(2))
        self.assertEqual(thermal_rise(F(2), F(1), F(3), F(6)), F(6))

    def test_partial_loop_missing_thermal_not_implied_by_drc(self):
        r = review(BOARD_ITEM, FIXTURE, LOOP[:-1], None, "pass")
        self.assertFalse(r["loop_closed"])
        self.assertIsNone(r["thermal_rise_paper_K"])
        self.assertEqual(r["release"], "not_evaluated")

    def test_loop_order_independent_verification(self):
        self.assertTrue(loop_closed(LOOP[1:]+LOOP[:1]))
        self.assertFalse(loop_closed((LOOP[0], LOOP[2], LOOP[1])))

    def test_invalid_geometry_and_thermal_refused(self):
        with self.assertRaises(ValueError):
            clearances(BOARD_ITEM, Box((0, 0, 0), (1, 2, 0)))
        with self.assertRaises(ValueError):
            thermal_rise(F(2), F(1), F(0), F(6))
